import array, math, time
import sounddevice as sd
from pathlib import Path

out = Path(r"C:\JARVIS\diagnostics\microphone_device_probe.log")
devices = [(i,d) for i,d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
lines = ["DEVICE PROBE — 3 seconds per input device"]
for index, device in devices:
    rate = int(device["default_samplerate"])
    levels = []
    errors = []
    def callback(indata, frames, time_info, status):
        if status:
            errors.append(str(status))
        values = array.array("h")
        values.frombytes(bytes(indata))
        if values:
            levels.append(math.sqrt(sum(v*v for v in values)/len(values)))
    try:
        with sd.RawInputStream(device=index, samplerate=rate, channels=1, dtype="int16", blocksize=0, callback=callback):
            time.sleep(3)
        mean = sum(levels)/len(levels) if levels else 0
        peak = max(levels) if levels else 0
        lines.append(f"DEVICE {index} | {device['name']} | rate={rate} | blocks={len(levels)} | mean_rms={mean:.1f} | max_block_rms={peak:.1f} | statuses={';'.join(errors[:2])}")
    except Exception as exc:
        lines.append(f"DEVICE {index} | {device['name']} | ERROR {type(exc).__name__}: {str(exc)[:180]}")
out.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines), flush=True)
