from pathlib import Path
from datetime import datetime
import hashlib
import json
import shutil

root = Path(r"C:\JARVIS")
files = [
    "voice/listener.py",
    "voice/speaker.py",
    "voice/gui_worker.py",
    "interface/views/main_window.py",
    "interface/app.py",
    "config.py",
    "requirements.txt",
]
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
dest = root / "backups" / f"phase-4-pre-change-{stamp}"
dest.mkdir(parents=True, exist_ok=False)
manifest = []
for rel in files:
    src = root / rel
    if not src.is_file():
        continue
    target = dest / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target)
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    manifest.append({"file": rel, "sha256": digest, "size": src.stat().st_size})
(dest / "SNAPSHOT-MANIFEST.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("BACKUP", dest)
print("FILES", len(manifest))
for item in manifest:
    print(item["file"], item["sha256"])
