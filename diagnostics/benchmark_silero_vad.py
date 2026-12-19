from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import SILERO_VAD_MODEL_PATH
from voice.vad import SileroVAD

vad = SileroVAD(SILERO_VAD_MODEL_PATH, 16000)
block = bytes(8000)  # 250 ms, mono PCM16 at 16 kHz
count = 40  # 10 seconds of synthetic silence
start = time.perf_counter()
for _ in range(count):
    vad.process(block)
elapsed = time.perf_counter() - start
print("AUDIO_SECONDS", count * 0.25)
print("PROCESSING_SECONDS", round(elapsed, 4))
print("REALTIME_FACTOR", round(elapsed / (count * 0.25), 4))
print("MILLISECONDS_PER_BLOCK", round(elapsed * 1000 / count, 3))
