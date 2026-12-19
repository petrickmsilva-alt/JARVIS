from pathlib import Path
import shutil, datetime
root=Path(r"C:\JARVIS")
stamp="agents-integration-20261212"
backup=root/"backups"/stamp
backup.mkdir(parents=True,exist_ok=True)
files=[
"automation/agent_runtime.py",
"agents/open-agent/apps/cli/src/runtime.ts",
"tests/unit/test_agent_tools.py",
]
for rel in files:
    src=root/rel
    dst=backup/rel
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dst)
print("BACKUP_CREATED",backup)
