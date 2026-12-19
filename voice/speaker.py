from __future__ import annotations

import asyncio
import ctypes
import logging
import os
import tempfile
import threading
import time
from pathlib import Path
from threading import Event
from typing import Any

from config import VOICE_RATE, VOICE_VOLUME, VOICE_ID

logger = logging.getLogger("jarvis.voice")


def _prosody(name: str, default: int, suffix: str) -> str:
    try:
        value = int(os.getenv(name, str(default)).rstrip("%Hz"))
    except ValueError:
        value = default
    value = max(-50, min(50, value))
    return f"{value:+d}{suffix}"


class JarvisSpeaker:
    """Neural pt-BR voice with local SAPI5 fallback and cancellable playback."""

    def __init__(self, engine: Any | None = None):
        # Injected engines are used by tests and explicitly select local SAPI5.
        self.engine = engine
        self.voices = []
        self.selected_voice = None
        self._injected_engine = engine is not None
        if self._injected_engine:
            self._configure_sapi_engine()

    def _ensure_sapi_engine(self):
        if self.engine is None:
            import pyttsx3
            self.engine = pyttsx3.init("sapi5")
            self._configure_sapi_engine()

    def _configure_sapi_engine(self):
        self.engine.setProperty("rate", VOICE_RATE)
        self.engine.setProperty("volume", VOICE_VOLUME)
        self.voices = self.engine.getProperty("voices") or []
        self.selected_voice = self._select_voice()
        if self.selected_voice:
            self.engine.setProperty("voice", self.selected_voice.id)
            logger.info("Voz local de contingência: %s", self.selected_voice.name)
        else:
            logger.warning("Nenhuma voz local compatível pt-BR instalada para contingência local.")

    def _select_voice(self):
        if not self.voices:
            return None

        requested_voice = os.getenv("EDGE_TTS_VOICE", "pt-BR-AntonioNeural").casefold()
        wants_female = any(name in requested_voice for name in ("francisca", "sonia", "maria", "thalita"))
        expected = ("female", "feminine") if wants_female else ("male", "masculine")
        if VOICE_ID:
            for voice in self.voices:
                if VOICE_ID.casefold() in str(voice.id).casefold():
                    gender = str(getattr(voice, "gender", "")).casefold()
                    if gender in expected:
                        return voice
                    logger.warning("VOICE_ID não corresponde ao gênero da voz selecionada; ignorando.")
                    break
            else:
                logger.warning("VOICE_ID não corresponde a uma voz SAPI5 instalada.")

        portuguese = []
        for voice in self.voices:
            info = (
                str(voice.name) + " " + str(voice.id) + " " +
                str(getattr(voice, "languages", ""))
            ).casefold()
            if "pt-br" in info or "portuguese" in info or "portugues" in info:
                portuguese.append(voice)

        candidates = []
        for voice in portuguese:
            gender = str(getattr(voice, "gender", "")).casefold()
            name = (str(voice.name) + " " + str(voice.id)).casefold()
            names = ("maria", "francisca", "luciana", "thalita") if wants_female else ("antonio", "daniel", "ricardo")
            if gender in expected or (gender not in ("male", "masculine", "female", "feminine") and any(token in name for token in names)):
                candidates.append(voice)
        return candidates[0] if candidates else None

    @staticmethod
    async def _collect_edge_audio(text: str, voice: str, stop_event: Event | None):
        import edge_tts

        communicate = edge_tts.Communicate(
            text,
            voice,
            rate=_prosody("EDGE_TTS_RATE", 0, "%"),
            pitch=_prosody("EDGE_TTS_PITCH", 0, "Hz"),
            connect_timeout=8,
            receive_timeout=15,
            max_retries=1,
            retry_delay=0.2,
        )
        chunks = []
        stream = communicate.stream()
        try:
            async for item in stream:
                if stop_event and stop_event.is_set():
                    break
                if item.get("type") == "audio":
                    chunks.append(item.get("data", b""))
        finally:
            await stream.aclose()
        if stop_event and stop_event.is_set():
            return b""
        return b"".join(chunks)

    def _generate_edge_audio(self, text: str, stop_event: Event | None) -> bytes:
        voice = os.getenv("EDGE_TTS_VOICE", "pt-BR-AntonioNeural").strip()
        return asyncio.run(
            asyncio.wait_for(
                self._collect_edge_audio(text, voice, stop_event),
                timeout=30.0,
            )
        )

    @staticmethod
    def _play_mp3(audio: bytes, stop_event: Event | None) -> bool:
        if not audio:
            return False

        winmm = ctypes.WinDLL("winmm")
        send = winmm.mciSendStringW
        send.argtypes = [
            ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p
        ]
        send.restype = ctypes.c_uint

        path = None
        alias = f"jarvis_{threading.get_ident()}"
        opened = False
        try:
            with tempfile.NamedTemporaryFile(
                prefix="jarvis_tts_", suffix=".mp3", delete=False
            ) as file:
                file.write(audio)
                path = Path(file.name)

            error = send(f'open "{path}" type mpegvideo alias {alias}', None, 0, None)
            if error:
                raise RuntimeError(f"MCI não conseguiu abrir o áudio (código {error}).")
            opened = True

            error = send(f"play {alias}", None, 0, None)
            if error:
                raise RuntimeError(f"MCI não conseguiu reproduzir o áudio (código {error}).")

            while True:
                if stop_event and stop_event.is_set():
                    send(f"stop {alias}", None, 0, None)
                    return False

                mode = ctypes.create_unicode_buffer(64)
                error = send(f"status {alias} mode", mode, len(mode), None)
                if error:
                    raise RuntimeError(f"MCI perdeu o estado da reprodução (código {error}).")
                if mode.value.casefold() != "playing":
                    break
                time.sleep(0.02)

            return not (stop_event and stop_event.is_set())
        finally:
            if opened:
                if stop_event and stop_event.is_set():
                    send(f"stop {alias}", None, 0, None)
                send(f"close {alias}", None, 0, None)
            if path:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    logger.warning("Não foi possível remover o áudio temporário do Edge TTS.")

    def _speak_edge(self, text: str, stop_event: Event | None) -> bool:
        started = time.perf_counter()
        audio = self._generate_edge_audio(text, stop_event)
        if stop_event and stop_event.is_set():
            return False
        if not audio:
            raise RuntimeError("O serviço de voz neural não retornou áudio.")
        completed = self._play_mp3(audio, stop_event)
        logger.info(
            "Edge TTS concluído; geração %.2fs; bytes de áudio %d.",
            time.perf_counter() - started,
            len(audio),
        )
        return completed

    def _speak_sapi(self, text: str, stop_event: Event | None) -> bool:
        self._ensure_sapi_engine()
        if not self.selected_voice and not self._injected_engine:
            logger.error(
                "Voz neural indisponível e nenhuma voz local compatível pt-BR instalada; "
                "nenhuma outra voz será usada."
            )
            return False
        loop_started = False
        interrupted = False
        self.engine.say(str(text))
        try:
            self.engine.startLoop(False)
            loop_started = True
            while True:
                if stop_event and stop_event.is_set():
                    interrupted = True
                    self.engine.stop()
                    break
                self.engine.iterate()
                if not self.engine.isBusy():
                    break
                time.sleep(0.01)
        finally:
            if stop_event and stop_event.is_set() and not interrupted:
                interrupted = True
                self.engine.stop()
            if loop_started:
                self.engine.endLoop()
        return not interrupted

    def speak(self, text: str, stop_event: Event | None = None) -> bool:
        if not text or (stop_event and stop_event.is_set()):
            return False

        logger.info("Síntese iniciada; caracteres=%d.", len(text))
        if not self._injected_engine:
            try:
                return self._speak_edge(text, stop_event)
            except Exception as exc:
                logger.warning(
                    "Edge TTS indisponível (%s); acionando voz local.",
                    type(exc).__name__,
                )
                if stop_event and stop_event.is_set():
                    return False

        return self._speak_sapi(text, stop_event)

    def list_voices(self):
        self._ensure_sapi_engine()
        print("\nVOZES INSTALADAS NO WINDOWS:\n")
        for index, voice in enumerate(self.voices):
            print(f"{index}: {voice.name}")
            print(f"   ID: {voice.id}")
            print(f"   Genero: {getattr(voice, 'gender', 'nao informado')}")
            print()
