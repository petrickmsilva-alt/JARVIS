from __future__ import annotations
import hashlib
import importlib
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
snapshot = ROOT / "backups" / "phase-2b-pre-change-20261211-134303"
manifest = json.loads((snapshot / "SNAPSHOT-MANIFEST.json").read_text(encoding="utf-8"))
expected_changed = {
    "core/memory.py",
    "core/contracts/memory_store.py",
    "core/contracts/ai_provider.py",
    "ai/providers/openai_provider.py",
    "ai/providers/ollama_provider.py",
    "ai/engine.py",
    "core/assistant.py",
    "tests/unit/test_core_engine.py",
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
    "core.services.settings", "ai.engine",
    "ai.providers.openai_provider", "ai.providers.ollama_provider",
    "voice.listener", "voice.speaker",
]
import_errors = []
for name in modules:
    try:
        importlib.import_module(name)
    except Exception as exc:
        import_errors.append((name, type(exc).__name__))

db = ROOT / "database" / "jarvis.db"
backup = snapshot / "jarvis.db.pre-phase-2b.sqlite"

def read_original_rows(path):
    uri = "file:" + path.resolve().as_posix() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        return conn.execute(
            "SELECT id, role, content, created_at FROM conversations ORDER BY id"
        ).fetchall()

before = read_original_rows(backup)
after = read_original_rows(db)
with sqlite3.connect("file:" + db.resolve().as_posix() + "?mode=ro", uri=True) as conn:
    tables = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(conversations)")
    }
    session_count = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    legacy_count = conn.execute(
        "SELECT COUNT(*) FROM conversations WHERE session_id IS NULL"
    ).fetchone()[0]

unexpected = sorted(set(changed) - expected_changed)
print("SNAPSHOT_FILES", len(manifest["files"]))
print("CHANGED_FILES", sorted(changed))
print("UNEXPECTED_CHANGES", unexpected)
print("MISSING_BASELINE_FILES", missing)
print("IMPORT_ERRORS", import_errors)
print("DATABASE_BACKUP_MESSAGE_COUNT", len(before))
print("DATABASE_CURRENT_MESSAGE_COUNT", len(after))
print("LEGACY_ROWS_IDENTICAL", before == after)
print("SESSIONS_TABLE_PRESENT", "sessions" in tables)
print("SESSION_ID_COLUMN_PRESENT", "session_id" in columns)
print("SESSIONS_CREATED_BY_MIGRATION", session_count)
print("LEGACY_ROWS_WITHOUT_SESSION", legacy_count)
print("ENV_FILE_EXISTS", (ROOT / ".env").exists())
print("VOSK_MODEL_EXISTS", (ROOT / "models" / "vosk-model-small-pt-0.3").exists())

if (
    missing or unexpected or import_errors or before != after
    or "sessions" not in tables or "session_id" not in columns
):
    raise SystemExit(1)
