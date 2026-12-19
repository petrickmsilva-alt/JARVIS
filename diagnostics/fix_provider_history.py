from pathlib import Path
p=Path(r"C:\JARVIS\ai\providers\openai_provider.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''            if not messages or messages[-1]["role"] != "user" or messages[-1]["content"] != prompt:
                messages.append({"role": "user", "content": prompt})
''','''            if not messages or messages[-1]["role"] != "user":
                messages.append({"role": "user", "content": prompt})
''')
p.write_text(s,encoding="utf-8")
print("MESSAGE_HISTORY_COMPATIBILITY_OK")
