from __future__ import annotations

import array
import io
import json
import math
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import sounddevice as sd
from vosk import KaldiRecognizer, Model, SetLogLevel
from openai import OpenAI

from config import OPENAI_API_KEY, VOSK_MODEL_PATH

SAMPLE_RATE = 16000
DURATION_SECONDS = 15
BLOCK_SAMPLES = 4000
LOG_PATH = ROOT / "diagnostics" / "advanced_voice_capture.log"


def samples_from_bytes(raw: bytes) -> array.array:
    values = array.array("h")
    values.frombytes(raw[: len(raw) - (len(raw) % 2)])
    return values


def rms(values) -> float:
    if not values:
        return 0.0
    return math.sqrt(sum(float(value) * float(value) for value in values) / len(values))


def main() -> int:
    sys.stdout = open(LOG_PATH, "w", encoding="utf-8", buffering=1)
    sys.stderr = sys.stdout
    print("JARVIS_ADVANCED_VOICE_DIAGNOSTIC", flush=True)
    print("Default audio device:", sd.default.device, flush=True)
    print(
        "Input devices:",
        json.dumps(
            [
                {
                    "index": index,
                    "name": device["name"],
                    "channels": device["max_input_channels"],
                    "default_rate": device["default_samplerate"],
                }
                for index, device in enumerate(sd.query_devices())
                if device["max_input_channels"] > 0
            ],
            ensure_ascii=False,
        ),
        flush=True,
    )
    print("CAPTURA_COMECA_EM_10_SEGUNDOS", flush=True)
    for remaining in range(10, 0, -1):
        print(f"INICIANDO_EM_{remaining}", flush=True)
        time.sleep(1)

    captured_blocks = []

    def audio_callback(indata, frames, time_info, status):
        if status:
            print("AUDIO_STATUS:", str(status), flush=True)
        captured_blocks.append(bytes(indata))

    print("CAPTURA_INICIADA", flush=True)
    with sd.RawInputStream(
        samplerate=SAMPLE_RATE,
        blocksize=BLOCK_SAMPLES,
        dtype="int16",
        channels=1,
        callback=audio_callback,
    ):
        time.sleep(DURATION_SECONDS)

    raw_audio = b"".join(captured_blocks)
    samples = samples_from_bytes(raw_audio)
    peak = max((abs(value) for value in samples), default=0)
    rms_value = rms(samples)
    clipped_percent = (
        sum(1 for value in samples if abs(value) >= 32700) * 100 / len(samples)
        if samples else 0.0
    )
    frame_rms = [
        rms(samples[start : start + BLOCK_SAMPLES])
        for start in range(0, len(samples), BLOCK_SAMPLES)
        if samples[start : start + BLOCK_SAMPLES]
    ]
    silence_percent = (
        sum(1 for value in frame_rms if value < 180) * 100 / len(frame_rms)
        if frame_rms else 100.0
    )

    SetLogLevel(-1)
    model = Model(str(VOSK_MODEL_PATH))
    recognizer = KaldiRecognizer(model, SAMPLE_RATE)
    recognizer.SetWords(True)
    local_segments = []
    word_results = []

    for offset in range(0, len(raw_audio), BLOCK_SAMPLES * 2):
        chunk = raw_audio[offset : offset + BLOCK_SAMPLES * 2]
        if recognizer.AcceptWaveform(chunk):
            result = json.loads(recognizer.Result())
            if result.get("text"):
                local_segments.append(result["text"])
            word_results.extend(result.get("result", []))

    final_result = json.loads(recognizer.FinalResult())
    if final_result.get("text"):
        local_segments.append(final_result["text"])
    word_results.extend(final_result.get("result", []))

    local_text = " ".join(local_segments).strip()
    confidences = [
        float(word["conf"])
        for word in word_results
        if isinstance(word, dict)
        and isinstance(word.get("conf"), (int, float))
    ]
    average_confidence = (
        sum(confidences) / len(confidences) if confidences else None
    )

    print(
        "ACOUSTIC_METRICS",
        json.dumps(
            {
                "captured_seconds": round(len(samples) / SAMPLE_RATE, 2),
                "sample_rate": SAMPLE_RATE,
                "rms": round(rms_value, 1),
                "peak": peak,
                "clipped_percent": round(clipped_percent, 4),
                "silent_frames_percent": round(silence_percent, 1),
                "analyzed_frames": len(frame_rms),
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    print("VOSK_TRANSCRIPTION:", local_text or "[sem transcricao]", flush=True)
    print(
        "VOSK_AVERAGE_CONFIDENCE:",
        round(average_confidence, 4) if average_confidence is not None else "indisponivel",
        flush=True,
    )

    if not OPENAI_API_KEY:
        print("OPENAI_TRANSCRIPTION_ERROR: chave nao configurada", flush=True)
        return 2

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(raw_audio)
    wav_buffer.seek(0)
    wav_buffer.name = "jarvis-diagnostic.wav"

    client = OpenAI(api_key=OPENAI_API_KEY, timeout=25, max_retries=0)
    try:
        cloud_result = client.audio.transcriptions.create(
            model="gpt-4o-mini-transcribe",
            file=wav_buffer,
            language="pt",
        )
        print("OPENAI_TRANSCRIPTION:", getattr(cloud_result, "text", "").strip(), flush=True)
    except Exception as error:
        print("OPENAI_TRANSCRIPTION_ERROR:", type(error).__name__, str(error)[:300], flush=True)
    finally:
        client.close()

    print("DIAGNOSTIC_COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
