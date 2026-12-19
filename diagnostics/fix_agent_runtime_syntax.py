from pathlib import Path
p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''                and not any(token in item.name.casefold() for token in ("password", "credential", "private_key", "api_key"))
            ][:150]
            ]
''','''                and not any(token in item.name.casefold() for token in ("password", "credential", "private_key", "api_key"))
            ][:150]
''')
p.write_text(s,encoding="utf-8")
print("AGENT_RUNTIME_SYNTAX_FIX_OK")
