import sqlite3, sys
import psutil
p = psutil.Process()
m = psutil.virtual_memory()
db = sqlite3.connect(r"C:\\JARVIS\\database\\jarvis.db")
print("PYTHON", sys.version.split()[0])
print("RAM_GB", round(m.total / 1024**3, 2), "AVAILABLE_GB", round(m.available / 1024**3, 2))
print("CPU_LOGICAL", psutil.cpu_count())
print("JARVIS_PROCESS_RSS_MB", round(p.memory_info().rss / 1024**2, 1))
print("DB_TABLES", [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")])
for table in ("conversations", "sessions"):
    try: print(table.upper(), db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    except sqlite3.Error: pass
try:
    db.execute("CREATE VIRTUAL TABLE temp.fts_probe USING fts5(content)")
    print("SQLITE_FTS5", "AVAILABLE")
except sqlite3.Error as e:
    print("SQLITE_FTS5", "UNAVAILABLE", type(e).__name__)
db.close()
