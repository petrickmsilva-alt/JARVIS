from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "models" / "silero_vad.onnx"
URL = (
    "https://github.com/snakers4/silero-vad/raw/refs/tags/v6.2.3/"
    "src/silero_vad/data/silero_vad.onnx"
)
EXPECTED_SHA256 = "1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174e65279d8788e3"


def main() -> int:
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    temporary = DESTINATION.with_suffix(".onnx.download")
    request = urllib.request.Request(
        URL,
        headers={"User-Agent": "JARVIS-Voice-Setup/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = response.read()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != EXPECTED_SHA256:
            raise RuntimeError(
                f"SHA-256 inválido para Silero VAD: {digest}"
            )
        temporary.write_bytes(payload)
        temporary.replace(DESTINATION)
        print(f"Silero VAD instalado e validado: {DESTINATION}")
        print(f"SHA-256: {digest}")
        return 0
    finally:
        if temporary.exists():
            temporary.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
