from pathlib import Path
p=Path(r"C:\JARVIS\automation\windows\desktop.py")
s=p.read_text(encoding="utf-8")
s=s.replace("import os\n", "import os\nimport unicodedata\n")
insert='''    @staticmethod
    def _normalize_app_name(value: str) -> str:
        import re
        text = unicodedata.normalize("NFKD", (value or "").casefold())
        text = "".join(char for char in text if not unicodedata.combining(char))
        return " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())

    def open_application(self, application_name: str) -> str:
        query = self._normalize_app_name(application_name)
        if not query:
            raise ValueError("Informe o nome do aplicativo.")
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
        programdata = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
        roots = [
            appdata / "Microsoft/Windows/Start Menu/Programs",
            programdata / "Microsoft/Windows/Start Menu/Programs",
        ]
        shortcuts = []
        for root in roots:
            if root.is_dir():
                try:
                    shortcuts.extend(root.rglob("*.lnk"))
                except OSError:
                    continue
        exact = [item for item in shortcuts if self._normalize_app_name(item.stem) == query]
        matches = exact or [
            item for item in shortcuts
            if query in self._normalize_app_name(item.stem)
        ]
        if not matches:
            raise DesktopAutomationError("Não encontrei um atalho de menu Iniciar com esse nome.")
        if len(matches) > 1:
            names = ", ".join(item.stem for item in matches[:8])
            raise DesktopAutomationError(f"Há mais de um aplicativo correspondente: {names}. Especifique melhor.")
        os.startfile(str(matches[0]))
        return f"Aplicativo iniciado: {matches[0].stem}."

'''
marker="    def open_path(self, path: str) -> str:\n"
if marker not in s:
    raise SystemExit("DESKTOP_OPEN_PATH_MARKER_NOT_FOUND")
s=s.replace(marker,insert+marker,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''{"type": "function", "function": {"name": "open_application", "description": "Abre um aplicativo permitido no computador.", "parameters": {"type": "object", "properties": {"application": {"type": "string", "enum": ["calculadora", "powershell", "bloco de notas", "explorador de arquivos", "painel de controle"]}}, "required": ["application"], "additionalProperties": False}}},
''','''{"type": "function", "function": {"name": "open_application", "description": "Abre um aplicativo conhecido pelo Windows ou um atalho instalado no menu Iniciar. Não executa comandos ou argumentos arbitrários.", "parameters": {"type": "object", "properties": {"application": {"type": "string", "minLength": 1, "maxLength": 120}}, "required": ["application"], "additionalProperties": False}}},
''')
s=s.replace('''            if result is None:
                raise ValueError("Aplicativo fora da lista autorizada.")
            return result
''','''            if result is not None:
                return result
            return self.desktop.open_application(app)
''')
p.write_text(s,encoding="utf-8")
print("DYNAMIC_APP_LAUNCHER_OK")
