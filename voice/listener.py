from __future__ import annotations

import io
import json
import logging
import math
import os
import queue
import threading
import time
import unicodedata
import wave
from array import array
from collections import deque

import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

from config import SILERO_VAD_MODEL_PATH, VOSK_MODEL_PATH
from voice.vad import SileroVAD
from voice.wake_word import extract_wake_command


class VoiceListener:
    # O microfone WASAPI trabalha nativamente em 44.1 kHz neste computador.
    # A captura ocorre nessa taxa e é convertida em memória para 16 kHz mono,
    # formato esperado pelo modelo Vosk em português.
    SAMPLE_RATE = 16000
    BLOCK_SIZE = 4000  # 250 ms no fluxo de destino de 16 kHz
    AUDIO_QUEUE_BLOCKS = 12
    CONFIDENCE_THRESHOLD = 0.62
    MAX_UTTERANCE_BLOCKS = 240  # até 60 s de áudio em memória por fala
    VAD_THRESHOLD = 0.45
    SILENCE_BLOCKS_TO_FINALIZE = 4  # 1 s de silêncio; tolera pausas naturais
    PRE_ROLL_BLOCKS = 2  # 500 ms para não cortar o início da fala
    INPUT_DEVICE_HINT = "Microphone (2- High Definition Audio Device)"

    def __init__(
        self, speaker, on_command, should_stop=None, stop_event=None,
        on_status=None, on_audio_level=None, on_audio_spectrum=None, transcribe_audio=None,
        has_pending_approval=None,
    ):
        self.speaker = speaker
        self.on_command = on_command
        self.should_stop = should_stop or (lambda: False)
        self.stop_event = stop_event or threading.Event()
        self.on_status = on_status or (lambda _status: None)
        self.on_audio_level = on_audio_level or (lambda _level: None)
        self.on_audio_spectrum = on_audio_spectrum or (lambda _spectrum: None)
        self.transcribe_audio = transcribe_audio
        self.has_pending_approval = has_pending_approval or (lambda: False)
        self.logger = logging.getLogger("jarvis.voice")
        self.audio_queue = queue.Queue(maxsize=self.AUDIO_QUEUE_BLOCKS)
        self.muted = False
        self.awaiting_command = False
        self.conversation_mode = False
        self.stop_requested = False
        self.last_partial = ""
        self.utterance_audio = []
        self.pending_text_parts = []
        self.pending_results = []
        self.pre_roll = deque(maxlen=self.PRE_ROLL_BLOCKS)
        self.speech_active = False
        self.silence_blocks = 0
        self.vad = None

        self.input_device, self.capture_sample_rate = self._resolve_input_device()
        self.sample_rate = self.SAMPLE_RATE
        self.block_size = max(
            1024,
            int(round(self.capture_sample_rate * self.BLOCK_SIZE / self.SAMPLE_RATE)),
        )

        SetLogLevel(-1)
        self.on_status("CARREGANDO MODELO VOSK")
        self.model = Model(str(VOSK_MODEL_PATH))
        self.recognizer = self._new_recognizer()
        try:
            self.vad = SileroVAD(SILERO_VAD_MODEL_PATH, self.sample_rate)
            self.logger.info("Silero VAD ONNX carregado; execução CPU com uma thread.")
        except Exception:
            self.vad = None
            self.logger.exception(
                "Silero VAD indisponível; usando endpointing nativo do Vosk como fallback."
            )

    @classmethod
    def _resolve_input_device(cls):
        """Resolve o microfone pelo nome e prioriza WASAPI, sem índice fixo."""
        devices = sd.query_devices()
        hostapis = sd.query_hostapis()
        hint = os.getenv("JARVIS_INPUT_DEVICE", cls.INPUT_DEVICE_HINT).casefold()
        candidates = []
        for index, device in enumerate(devices):
            if int(device.get("max_input_channels", 0)) < 1:
                continue
            name = str(device.get("name", ""))
            if hint not in name.casefold():
                continue
            hostapi_index = int(device.get("hostapi", -1))
            hostapi_name = ""
            if 0 <= hostapi_index < len(hostapis):
                hostapi_name = str(hostapis[hostapi_index].get("name", ""))
            rate = int(round(float(device.get("default_samplerate") or 44100)))
            priority = 0 if "WASAPI" in hostapi_name.upper() else 1
            candidates.append((priority, index, rate))

        if not candidates:
            raise RuntimeError(
                "Microfone configurado não encontrado: "
                f"{os.getenv('JARVIS_INPUT_DEVICE', cls.INPUT_DEVICE_HINT)}"
            )

        candidates.sort(key=lambda item: (item[0], item[1]))
        _, index, rate = candidates[0]
        sd.check_input_settings(
            device=index, channels=1, samplerate=rate, dtype="int16"
        )
        return index, rate

    def _new_recognizer(self):
        recognizer = KaldiRecognizer(self.model, self.sample_rate)
        if hasattr(recognizer, "SetWords"):
            recognizer.SetWords(True)
        return recognizer

    @staticmethod
    def _resample_audio(raw_audio: bytes, source_rate: int, target_rate: int = SAMPLE_RATE) -> bytes:
        """Reamostragem linear PCM16 mono, sem dependências nativas ou gravação."""
        if source_rate <= 0 or target_rate <= 0:
            raise ValueError("Taxas de amostragem inválidas.")
        if source_rate == target_rate:
            return raw_audio
        usable = len(raw_audio) - (len(raw_audio) % 2)
        if usable == 0:
            return b""
        source = array("h")
        source.frombytes(raw_audio[:usable])
        if not source:
            return b""

        output_count = int(round(len(source) * target_rate / source_rate))
        output = array("h")
        for index in range(output_count):
            position = index * source_rate / target_rate
            left = int(position)
            if left >= len(source) - 1:
                sample = source[-1]
            else:
                fraction = position - left
                sample = int(round(
                    source[left] + (source[left + 1] - source[left]) * fraction
                ))
            output.append(max(-32768, min(32767, sample)))
        return output.tobytes()

    @staticmethod
    def _wav_bytes(raw_audio: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(raw_audio)
        return output.getvalue()

    @staticmethod
    def _confidence(result: dict) -> float | None:
        words = result.get("result")
        if not isinstance(words, list) or not words:
            return None
        values = [
            float(word["conf"]) for word in words
            if isinstance(word, dict) and isinstance(word.get("conf"), (int, float))
        ]
        return sum(values) / len(values) if values else None

    @staticmethod
    def _spectrum_bands(audio_data: bytes, sample_rate: int = SAMPLE_RATE) -> tuple[float, ...]:
        samples = array("h")
        samples.frombytes(audio_data[: len(audio_data) - (len(audio_data) % 2)])
        if len(samples) < 256:
            return (0.0,) * 32
        stride = max(1, int(round(sample_rate / 2000)))
        needed = 128 * stride
        recent_source = samples[-needed:]
        recent = [
            float(recent_source[min(index * stride, len(recent_source) - 1)])
            for index in range(128)
        ]
        windowed = [
            recent[index] * (0.5 - 0.5 * math.cos(2 * math.pi * index / 127))
            for index in range(128)
        ]
        magnitudes = []
        for frequency_bin in range(1, 65):
            real = 0.0
            imaginary = 0.0
            for sample_index, sample in enumerate(windowed):
                angle = 2 * math.pi * frequency_bin * sample_index / 128
                real += sample * math.cos(angle)
                imaginary -= sample * math.sin(angle)
            magnitudes.append(math.sqrt(real * real + imaginary * imaginary))
        energies = [
            math.sqrt((magnitudes[index * 2] ** 2 + magnitudes[index * 2 + 1] ** 2) / 2)
            for index in range(32)
        ]
        peak = max(energies, default=0.0)
        if peak <= 0:
            return (0.0,) * 32
        stride_rms = max(1, len(samples) // 2000)
        rms_samples = samples[::stride_rms]
        rms = math.sqrt(sum(value * value for value in rms_samples) / len(rms_samples))
        amplitude = min(1.0, rms / 8000.0)
        return tuple(min(1.0, (energy / peak) * amplitude) for energy in energies)

    def _audio_callback(self, indata, frames, time_info, status):
        if self.muted or self.stop_event.is_set():
            self.on_audio_level(0.0)
            return
        if status:
            self.on_status("AVISO NO MICROFONE")
        audio_data = bytes(indata)
        try:
            samples = array("h")
            samples.frombytes(audio_data[: len(audio_data) - (len(audio_data) % 2)])
            if samples:
                stride = max(1, len(samples) // 500)
                sampled = samples[::stride]
                rms = math.sqrt(sum(value * value for value in sampled) / len(sampled))
                normalized_level = min(1.0, rms / 12000.0)
                self.on_audio_level(normalized_level)
        except (ValueError, ZeroDivisionError):
            self.on_audio_level(0.0)
        try:
            self.audio_queue.put_nowait(audio_data)
        except queue.Full:
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self.audio_queue.put_nowait(audio_data)
            except queue.Full:
                pass

    def _clear_audio_queue(self):
        while True:
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break

    def _speak(self, text):
        if not text or self.stop_event.is_set():
            return
        self.muted = True
        self._clear_audio_queue()
        self.on_audio_level(0.0)
        self.on_audio_spectrum((0.0,) * 32)
        self.on_status("JARVIS FALANDO")
        try:
            self.speaker.speak(text, stop_event=self.stop_event)
        finally:
            if not self.stop_event.is_set():
                time.sleep(0.12)
                self._clear_audio_queue()
                self._reset_utterance_state(reset_recognizer=True)
                self.muted = False
                self.on_status(
                    "CONVERSA ATIVA — PODE FALAR"
                    if getattr(self, "conversation_mode", False)
                    else "OUVINDO — DIGA JARVIS"
                )

    def _reset_utterance_state(self, reset_recognizer: bool = False) -> None:
        if reset_recognizer:
            self.recognizer = self._new_recognizer()
        self.utterance_audio.clear()
        self.pending_text_parts.clear()
        self.pending_results.clear()
        self.pre_roll.clear()
        self.speech_active = False
        self.silence_blocks = 0
        self.last_partial = ""
        if self.vad is not None:
            self.vad.reset()

    def _flush_utterance(self) -> None:
        try:
            final_result = json.loads(self.recognizer.FinalResult())
        except Exception:
            final_result = {}
            self.logger.exception("Falha ao finalizar segmento Vosk.")

        final_text = str(final_result.get("text", "")).strip()
        if final_text and (
            not self.pending_text_parts
            or final_text != self.pending_text_parts[-1]
        ):
            self.pending_text_parts.append(final_text)
            self.pending_results.append(final_result)

        recognized_text = " ".join(
            part.strip() for part in self.pending_text_parts if part.strip()
        ).strip()
        words = []
        for item in self.pending_results:
            if isinstance(item, dict) and isinstance(item.get("result"), list):
                words.extend(item["result"])
        result = {"result": words}
        audio_blocks = list(self.utterance_audio)

        self._reset_utterance_state(reset_recognizer=True)
        if recognized_text:
            recognized_text = self._improve_transcription(
                recognized_text, result, audio_blocks
            )
            self._process_text(recognized_text)
        elif not self.awaiting_command:
            self.on_status(
                "CONVERSA ATIVA — PODE FALAR"
                if self.conversation_mode
                else "OUVINDO — DIGA JARVIS"
            )

    def _consume_audio(self, audio_data: bytes) -> None:
        if getattr(self, "vad", None) is None:
            self.utterance_audio.append(audio_data)
            if len(self.utterance_audio) > self.MAX_UTTERANCE_BLOCKS:
                del self.utterance_audio[:-self.MAX_UTTERANCE_BLOCKS]
            if self.recognizer.AcceptWaveform(audio_data):
                result = json.loads(self.recognizer.Result())
                recognized_text = result.get("text", "")
                audio_blocks = list(self.utterance_audio)
                self.utterance_audio.clear()
                self.last_partial = ""
                if recognized_text:
                    recognized_text = self._improve_transcription(
                        recognized_text, result, audio_blocks
                    )
                    self._process_text(recognized_text)
                elif not self.awaiting_command:
                    self.on_status("OUVINDO — DIGA JARVIS")
            else:
                partial = json.loads(self.recognizer.PartialResult()).get("partial", "")
                if partial and partial != self.last_partial:
                    self.last_partial = partial
                    self.on_status(f"OUVINDO: {partial[:48]}")
            return

        probability = self.vad.process(audio_data)
        is_speech = probability >= self.VAD_THRESHOLD
        if is_speech:
            if not self.speech_active:
                self.speech_active = True
                self.utterance_audio = list(self.pre_roll)
                self.pre_roll.clear()
            self.silence_blocks = 0
            self.utterance_audio.append(audio_data)
        elif self.speech_active:
            self.utterance_audio.append(audio_data)
            self.silence_blocks += 1
        else:
            self.pre_roll.append(audio_data)

        if self.recognizer.AcceptWaveform(audio_data):
            result = json.loads(self.recognizer.Result())
            if result.get("text"):
                self.pending_text_parts.append(result["text"].strip())
                self.pending_results.append(result)
                # Se o VAD não detectar uma fala muito baixa, o resultado final
                # do Vosk funciona como fallback para não perder a frase.
                if not self.speech_active:
                    self.speech_active = True
                    self.utterance_audio = list(self.pre_roll)
                    self.pre_roll.clear()
                    self.silence_blocks = self.SILENCE_BLOCKS_TO_FINALIZE
        else:
            partial = json.loads(self.recognizer.PartialResult()).get("partial", "")
            if partial and partial != self.last_partial:
                self.last_partial = partial
                self.on_status(f"OUVINDO: {partial[:48]}")

        reached_limit = len(self.utterance_audio) >= self.MAX_UTTERANCE_BLOCKS
        reached_silence = self.silence_blocks >= self.SILENCE_BLOCKS_TO_FINALIZE
        if self.speech_active and (reached_limit or reached_silence):
            self._flush_utterance()

    def _improve_transcription(self, local_text: str, result: dict, audio_blocks: list[bytes]) -> str:
        confidence = self._confidence(result)
        # Sem confiança numérica, a qualidade local é desconhecida:
        # solicite uma segunda transcrição em vez de aprovar silenciosamente.
        # Uma confiança alta do Vosk não basta quando ele omite a palavra
        # de ativação: esse é justamente o erro que impede o JARVIS de despertar.
        local_has_wake_word, _ = extract_wake_command(local_text)
        pending_approval = bool(getattr(self, "has_pending_approval", lambda: False)())
        # Toda fala ativada por JARVIS e toda resposta a uma autorização passam
        # pela transcrição em nuvem. A fala curta de confirmação é especialmente
        # vulnerável a erros do modelo local; comandos ativados também precisam
        # preservar a palavra de ativação caso o ASR em nuvem a omita.
        # ASR em nuvem valida a fala finalizada para reduzir falsos reconhecimentos.
        if not self.transcribe_audio or not audio_blocks:
            return local_text
        self.on_status("APERFEIÇOANDO TRANSCRIÇÃO")
        logger = getattr(self, "logger", logging.getLogger("jarvis.voice"))
        try:
            audio = self._wav_bytes(b"".join(audio_blocks), self.sample_rate)
            cloud_text = self.transcribe_audio(audio)
            if isinstance(cloud_text, str) and cloud_text.strip():
                cloud_text = cloud_text.strip()
                cloud_has_wake_word, _ = extract_wake_command(cloud_text)
                recovered_wake = False

                # O Whisper pode reduzir uma saudação longa a uma expressão curta
                # ("bom dia, você está me ouvindo" -> "e aí"), apagando a ativação.
                # Só recuperamos a palavra quando o Vosk tem confiança suficiente,
                # a transcrição local começa com uma saudação inequívoca e a nuvem
                # devolve no máximo duas palavras sem qualquer alias de ativação.
                if not local_has_wake_word and not cloud_has_wake_word:
                    normalized_local = self._normalize_mode_phrase(local_text)
                    local_words = normalized_local.split()
                    cloud_words = self._normalize_mode_phrase(cloud_text).split()
                    greeting_prefixes = (
                        "bom dia", "boa tarde", "boa noite", "oi", "ola", "e ai",
                    )
                    local_is_greeting = any(
                        normalized_local == phrase
                        or normalized_local.startswith(phrase + " ")
                        for phrase in greeting_prefixes
                    )
                    if (
                        confidence is not None
                        and confidence >= self.CONFIDENCE_THRESHOLD
                        and local_is_greeting
                        and len(local_words) >= 3
                        and len(cloud_words) <= 2
                    ):
                        cloud_text = "jarvis " + local_text
                        cloud_has_wake_word = True
                        recovered_wake = True
                        logger.warning(
                            "Palavra de ativação recuperada por divergência ASR; "
                            "confiança_local=%.2f; local=%r; nuvem_curta=%r.",
                            confidence, local_text[:100], cloud_text[:100],
                        )

                if local_has_wake_word and not cloud_has_wake_word:
                    cloud_text = "jarvis " + cloud_text

                # Whisper ocasionalmente colapsa uma frase longa em uma resposta
                # curta ("E aí", "Obrigado", etc.). Quando Vosk apresenta confiança
                # alta e a transcrição local é substancialmente mais completa,
                # preservamos o conteúdo local em vez de descartar a fala do usuário.
                normalized_local = self._normalize_mode_phrase(local_text)
                normalized_cloud = self._normalize_mode_phrase(cloud_text)
                local_words = normalized_local.split()
                cloud_words = normalized_cloud.split()
                if (
                    not cloud_has_wake_word
                    and confidence is not None
                    and confidence >= 0.80
                    and len(local_words) >= 4
                    and len(cloud_words) <= 2
                    and not recovered_wake
                ):
                    logger.warning(
                        "Whisper retornou transcrição curta; preservando Vosk de alta confiança; "
                        "local=%r; nuvem=%r; confiança=%.2f.",
                        local_text[:120], cloud_text[:80], confidence,
                    )
                    self.on_status("TRANSCRIÇÃO LOCAL DE ALTA CONFIANÇA")
                    return local_text

                logger.info(
                    "Transcrição híbrida usada; local=%r; nuvem=%r; aprovação_pendente=%s; "
                    "ativacao_recuperada=%s.",
                    local_text[:100], cloud_text[:100], pending_approval, recovered_wake,
                )
                self.on_status("TRANSCRIÇÃO HÍBRIDA CONFIRMADA")
                return cloud_text
        except Exception:
            logger.exception("Falha na transcrição em nuvem; mantendo transcrição local.")
            self.on_status("TRANSCRIÇÃO LOCAL MANTIDA")
        return local_text

    @staticmethod
    def _normalize_mode_phrase(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", (value or "").casefold().strip())
        normalized = "".join(
            char for char in normalized if not unicodedata.combining(char)
        )
        normalized = "".join(
            char if char.isalnum() or char.isspace() else " "
            for char in normalized
        )
        return " ".join(normalized.split())

    def _process_text(self, text):
        text = (text or "").strip().lower()
        if not text:
            return
        self.on_status(f"RECONHECIDO: {text[:48]}")
        found_wake, command = extract_wake_command(text)
        pending_approval = bool(self.has_pending_approval())
        conversation_mode = bool(getattr(self, "conversation_mode", False))
        control_phrase = self._normalize_mode_phrase(command if found_wake else text)
        start_phrases = {
            "modo conversa", "iniciar conversa", "iniciar modo conversa",
            "vamos conversar", "conversa livre", "ativar conversa",
        }
        stop_phrases = {
            "encerrar conversa", "sair da conversa", "modo espera",
            "parar conversa", "desativar conversa", "voltar ao modo espera",
        }
        self.logger.info(
            "Entrada de voz reconhecida; wake=%s; conversa=%s; aguardando_aprovacao=%s; texto=%r.",
            found_wake, conversation_mode, pending_approval, text[:120],
        )

        if found_wake and control_phrase in start_phrases:
            self.awaiting_command = False
            self.conversation_mode = True
            self.on_status("CONVERSA ATIVA — PODE FALAR")
            self._speak(
                "Modo de conversa ativado, Diretor. Pode falar naturalmente comigo. "
                "Não precisa repetir Jarvis antes de cada frase."
            )
        elif (found_wake or conversation_mode) and control_phrase in stop_phrases:
            self.awaiting_command = False
            self.conversation_mode = False
            self.on_status("MODO DE ESPERA — DIGA JARVIS")
            self._speak("Modo de conversa encerrado. Voltarei a aguardar a palavra Jarvis.")
        elif found_wake:
            self.awaiting_command = False
            self.on_status("PALAVRA DE ATIVAÇÃO DETECTADA")
            if command:
                response = self.on_command(command)
                self._speak(response)
            else:
                self.awaiting_command = True
                self._speak("Pois não, Diretor. Estou ouvindo.")
        elif pending_approval:
            self.awaiting_command = False
            response = self.on_command(text)
            self._speak(response)
        elif conversation_mode:
            self.awaiting_command = False
            response = self.on_command(text)
            self._speak(response)
        elif self.awaiting_command:
            self.awaiting_command = False
            response = self.on_command(text)
            self._speak(response)
        else:
            self.on_status(f"NÃO ATIVADO: {text[:42]}")
        if self.should_stop():
            self.stop_requested = True

    def run(self):
        self.on_status("ABRINDO MICROFONE")
        try:
            device_info = sd.query_devices(self.input_device)
            self.on_status(
                f"MICROFONE ATIVO: {device_info.get('name', 'entrada')} "
                f"({self.capture_sample_rate} Hz → {self.sample_rate} Hz)"
            )
            with sd.RawInputStream(
                device=self.input_device,
                samplerate=self.capture_sample_rate,
                blocksize=self.block_size,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            ):
                self.on_status(
                    "CONVERSA ATIVA — PODE FALAR"
                    if getattr(self, "conversation_mode", False)
                    else "OUVINDO — DIGA JARVIS"
                )
                while not self.stop_requested and not self.stop_event.is_set():
                    if self.should_stop():
                        break
                    try:
                        native_audio_data = self.audio_queue.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if self.muted or self.stop_event.is_set():
                        continue
                    self.on_audio_spectrum(
                        self._spectrum_bands(native_audio_data, self.capture_sample_rate)
                    )
                    audio_data = self._resample_audio(
                        native_audio_data, self.capture_sample_rate, self.sample_rate
                    )
                    if not audio_data:
                        continue
                    self._consume_audio(audio_data)
        except Exception:
            self.on_status("ERRO DE ÁUDIO")
            raise
        finally:
            self.stop_event.set()
            self.on_audio_level(0.0)
            self.on_audio_spectrum((0.0,) * 32)
            self.on_status("VOZ DESATIVADA")
