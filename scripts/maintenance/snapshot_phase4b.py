from pathlib import Path
from datetime import datetime
import hashlib, json, shutil
root=Path(r"C:\JARVIS")
files=[
 "voice/listener.py","voice/gui_worker.py","voice/speaker.py",
 "ai/providers/openai_provider.py","core/services/settings.py",
 "requirements.txt","tests/unit/test_voice_integration.py",
]
stamp=datetime.now().strftime("%Y%m%d-%H%M%S")
dest=root/"backups"/f"phase-4b-diagnostics-pre-change-{stamp}"
dest.mkdir(parents=True,exist_ok=False)
manifest=[]
for rel in files:
 src=root/rel
 if src.is_file():
  dst=dest/rel; dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst)
  manifest.append({"file":rel,"sha256":hashlib.sha256(src.read_bytes()).hexdigest()})
(dest/"SNAPSHOT-MANIFEST.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print("BACKUP",dest)
print("FILES",len(manifest))
