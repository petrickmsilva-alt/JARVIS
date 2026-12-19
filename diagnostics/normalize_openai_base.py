from pathlib import Path
p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
s=s.replace(
'"OPENAI_BASE_URL": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),',
'"OPENAI_BASE_URL": os.environ.get("OPENAI_BASE_URL", "").strip() or "https://api.openai.com/v1",'
)
p.write_text(s,encoding="utf-8")
print("NORMALIZED_OPENAI_BASE_URL")
