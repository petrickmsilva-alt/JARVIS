from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(r"C:\JARVIS")
load_dotenv(BASE_DIR / ".env", override=True)

pythonw = BASE_DIR / ".venv" / "Scripts" / "pythonw.exe"
entrypoint = BASE_DIR / "main.py"
process = subprocess.Popen(
    [str(pythonw), str(entrypoint), *sys.argv[1:]],
    cwd=str(BASE_DIR),
    close_fds=True,
)
print(f"JARVIS_PID={process.pid}")
print("ENV_LOADED_OVERRIDE=True")
