import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import DATABASE_PATH
from core.memory import Memory

database = Path(DATABASE_PATH)
if not database.is_file():
    raise SystemExit(f"Banco não encontrado: {database}")
backup = (
    Path(__file__).resolve().parents[1]
    / "backups" / "long-term-memory-20261214"
    / "jarvis.db.pre-migration.bak"
)
backup.parent.mkdir(parents=True, exist_ok=True)
source = sqlite3.connect(str(database), timeout=15)
before = {
    "conversations": source.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
    "sessions": source.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
}
target = sqlite3.connect(str(backup))
source.backup(target)
target.close()
source.close()

memory = Memory(database)
after = {
    "conversations": memory.connection.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
    "sessions": memory.connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
    "saved_memories": memory.connection.execute("SELECT COUNT(*) FROM saved_memories").fetchone()[0],
    "fts_rows": memory.connection.execute("SELECT COUNT(*) FROM saved_memories_fts").fetchone()[0] if memory._fts_available else -1,
    "fts_available": memory._fts_available,
    "integrity": memory.connection.execute("PRAGMA integrity_check").fetchone()[0],
}
memory.close()
print("BACKUP_CREATED", backup.is_file(), "BYTES", backup.stat().st_size)
print("COUNTS_BEFORE", before)
print("COUNTS_AFTER", after)
if before["conversations"] != after["conversations"] or before["sessions"] != after["sessions"]:
    raise SystemExit("FALHA: contagens anteriores foram alteradas")
if after["integrity"] != "ok":
    raise SystemExit("FALHA: integrity_check não retornou ok")
print("MIGRATION_OK")
