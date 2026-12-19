from __future__ import annotations
import hashlib
import importlib
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
snapshot = ROOT / "backups" / "phase-2-pre-change-20261211-133123"
manifest = json.loads((snapshot / "SNAPSHOT-MANIFEST.json").read_text(encoding="utf-8"))
expected_changed = {
    "core/assistant.py",
    "docs/architecture/README.md",
    ".env.example",
}
changed, missing = [], []
for item in manifest["files"]:
    relative = item["path"].replace("\\", "/")
    path = ROOT / pathlib.Path(item["path"])
    if not path.exists():
        missing.append(relative)
    elif hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
        changed.append(relative)

modules = [
    "config", "main", "core.assistant", "core.memory",
    "core.contracts.ai_provider", "core.contracts.memory_store",
    "core.contracts.lifecycle", "core.services.settings",
    "core.services.logging_setup", "core.services.lifecycle",
    "ai.engine", "ai.providers.openai_provider",
    "ai.providers.ollama_provider", "voice.listener", "voice.speaker",
]
import_errors = []
for name in modules:
    try:
        importlib.import_module(name)
    except Exception as exc:
        import_errors.append((name, type(exc).__name__))

provider_smoke = []
try:
    from ai.providers.openai_provider import OpenAIProvider
    provider = OpenAIProvider("sk-test-key-not-valid", "gpt-4o-mini", 3)
    provider.close()
    provider_smoke.append("openai_sdk_init_ok_no_network")
except Exception as exc:
    provider_smoke.append("openai_sdk_init_failed:" + type(exc).__name__)
try:
    from ai.providers.ollama_provider import OllamaProvider
    provider = OllamaProvider("http://127.0.0.1:11434", "llama3.2", 3)
    provider.close()
    provider_smoke.append("ollama_adapter_init_ok_no_network")
except Exception as exc:
    provider_smoke.append("ollama_adapter_init_failed:" + type(exc).__name__)

db = ROOT / "database" / "jarvis.db"
db_tables = []
if db.exists():
    uri = "file:" + db.as_posix() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        db_tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()

unexpected = sorted(set(changed) - expected_changed)
print("SNAPSHOT_FILES", len(manifest["files"]))
print("CHANGED_BASELINE_FILES", sorted(changed))
print("UNEXPECTED_BASELINE_CHANGES", unexpected)
print("MISSING_BASELINE_FILES", missing)
print("IMPORT_ERRORS", import_errors)
print("PROVIDER_SMOKE", provider_smoke)
print("DATABASE_TABLES_READ_ONLY", db_tables)
print("ENV_FILE_EXISTS", (ROOT / ".env").exists())
print("VOSK_MODEL_EXISTS", (ROOT / "models" / "vosk-model-small-pt-0.3").exists())
print("PYTHON", sys.version.split()[0])
if missing or import_errors or unexpected or any("failed" in x for x in provider_smoke):
    raise SystemExit(1)
