from pathlib import Path
p=Path(r"C:\JARVIS\automation\windows\uia.py")
s=p.read_text(encoding="utf-8")
s=s.replace("import uiautomation as auto\n", "import uiautomation as auto\n\nfrom automation.policy import ApprovalRequired\n")
s=s.replace('''        if self._sensitive(name):
            raise UIAutomationError("O controle pode concluir uma ação sensível; confirme essa ação pela interface.")
''','''        if self._sensitive(name):
            raise ApprovalRequired(f"Confirme o acionamento do controle sensível: {name}.")
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8").replace("import shutil\n","")
s=s.replace('''        parts = {part.casefold() for part in path.parts}
        if parts & cls.SECRET_PARTS or path.name.casefold() in cls.SECRET_PARTS:
            raise PermissionError("Acesso automatizado a arquivos de credenciais foi bloqueado.")
''','''        parts = {part.casefold() for part in path.parts}
        sensitive = any(
            part in cls.SECRET_PARTS
            or part.startswith(".env")
            or any(token in part for token in ("credential", "password", "private_key", "api_key"))
            for part in parts
        )
        if sensitive:
            raise PermissionError("Acesso automatizado a arquivos de credenciais foi bloqueado.")
''')
s=s.replace('''                {"name": item.name, "type": "directory" if item.is_dir() else "file"}
                for item in sorted(path.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.casefold()))[:150]
''','''                {"name": item.name, "type": "directory" if item.is_dir() else "file"}
                for item in sorted(path.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.casefold()))
                if not item.name.casefold().startswith(".env")
                and not any(token in item.name.casefold() for token in ("password", "credential", "private_key", "api_key"))
            ][:150]
''')
p.write_text(s,encoding="utf-8")
print("SECURITY_REFINEMENTS_OK")
