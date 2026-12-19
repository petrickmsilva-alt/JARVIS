from pathlib import Path
p=Path(r"C:\JARVIS\automation\windows\uia.py")
s=p.read_text(encoding="utf-8")
s=s.replace("    def click_control(self, window_title: str, control_name: str) -> str:\n", "    def click_control(self, window_title: str, control_name: str, *, confirmed: bool = False) -> str:\n")
s=s.replace('''        if self._sensitive(name):
            raise ApprovalRequired(f"Confirme o acionamento do controle sensível: {name}.")
''','''        if self._sensitive(name) and not confirmed:
            raise ApprovalRequired(f"Confirme o acionamento do controle sensível: {name}.")
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace("import json\n", "import json\nimport os\nimport shutil\n")
# Insert tools after computer_list_windows definition.
needle='''        {"type": "function", "function": {"name": "computer_list_windows", "description": "Lista as janelas abertas no Windows.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
'''
replacement=needle+'''        {"type": "function", "function": {"name": "computer_focus_window", "description": "Traz uma janela existente para primeiro plano pelo título.", "parameters": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"], "additionalProperties": False}}},
'''
if needle not in s: raise SystemExit("WINDOW_TOOL_INSERT_NOT_FOUND")
s=s.replace(needle,replacement,1)
# Add filesystem tools after filesystem_list.
needle='''        {"type": "function", "function": {"name": "filesystem_list", "description": "Lista arquivos e pastas em um caminho local.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}}},
'''
replacement=needle+'''        {"type": "function", "function": {"name": "filesystem_search", "description": "Pesquisa nomes de arquivos e pastas dentro de uma pasta.", "parameters": {"type": "object", "properties": {"root": {"type": "string"}, "query": {"type": "string"}}, "required": ["root", "query"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_copy", "description": "Copia um arquivo local. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"source": {"type": "string"}, "destination": {"type": "string"}}, "required": ["source", "destination"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_move", "description": "Move um arquivo local. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"source": {"type": "string"}, "destination": {"type": "string"}}, "required": ["source", "destination"], "additionalProperties": False}}},
'''
if needle not in s: raise SystemExit("FILESYSTEM_TOOL_INSERT_NOT_FOUND")
s=s.replace(needle,replacement,1)
# Add dispatch for focus window.
needle='''        if name == "computer_list_windows":
            return self.uia.list_windows()

'''
replacement=needle+'''        if name == "computer_focus_window":
            return self.desktop.focus_window(str(args["title"]))

'''
s=s.replace(needle,replacement,1)
# Confirmed semantic click.
s=s.replace('''        if name == "computer_click_control":
            return self.uia.click_control(str(args["window_title"]), str(args["control_name"]))
''','''        if name == "computer_click_control":
            return self.uia.click_control(
                str(args["window_title"]), str(args["control_name"]), confirmed=confirmed
            )
''')
# Restrict text file read extensions.
s=s.replace('''            if path.stat().st_size > 100_000:
                raise ValueError("Arquivo excede o limite de leitura de 100 KB.")
            return path.read_text(encoding="utf-8", errors="replace")[:50_000]

        if name == "filesystem_create_folder":
''','''            allowed_extensions = {".txt", ".md", ".json", ".csv", ".log", ".ini", ".cfg", ".py", ".ps1", ".bat", ".cmd", ".html", ".css", ".js", ".xml", ".yaml", ".yml", ".toml"}
            if path.suffix.casefold() not in allowed_extensions:
                raise ValueError("Tipo de arquivo não textual ou não suportado para leitura.")
            if path.stat().st_size > 100_000:
                raise ValueError("Arquivo excede o limite de leitura de 100 KB.")
            return path.read_text(encoding="utf-8", errors="replace")[:50_000]

        if name == "filesystem_search":
            root = self._path(str(args["root"]))
            query = str(args["query"]).strip().casefold()
            if not root.is_dir() or not query or len(query) > 100:
                raise ValueError("Pasta ou termo de pesquisa inválido.")
            skipped = {"$recycle.bin", "system volume information", "windows", "program files", "program files (x86)", "programdata", ".venv", "node_modules", ".git", "appdata"}
            matches = []
            inspected = 0
            for current, directories, files in os.walk(root):
                directories[:] = [name for name in directories if name.casefold() not in skipped and not name.casefold().startswith(".env")]
                for name in directories + files:
                    inspected += 1
                    if inspected > 5000:
                        break
                    low = name.casefold()
                    if query in low and not low.startswith(".env") and not any(token in low for token in ("password", "credential", "private_key", "api_key")):
                        matches.append(str(Path(current) / name))
                        if len(matches) >= 100:
                            break
                if inspected > 5000 or len(matches) >= 100:
                    break
            return {"matches": matches, "truncated": inspected > 5000 or len(matches) >= 100}

        if name in {"filesystem_copy", "filesystem_move"}:
            source = self._path(str(args["source"]))
            destination = self._path(str(args["destination"]))
            self._assert_writable(destination)
            if name == "filesystem_move":
                self._assert_writable(source)
            if not source.is_file():
                raise ValueError("Por segurança, cópia e movimentação automatizadas aceitam somente arquivos.")
            if destination.exists():
                raise FileExistsError("O destino já existe; não será sobrescrito.")
            if not confirmed:
                verb = "copiar" if name == "filesystem_copy" else "mover"
                raise ApprovalRequired(f"Confirme {verb} {source.name} para {destination}.")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if name == "filesystem_copy":
                shutil.copy2(source, destination)
                return f"Arquivo copiado: {destination.name}."
            shutil.move(str(source), str(destination))
            return f"Arquivo movido: {destination.name}."

        if name == "filesystem_create_folder":
''')
p.write_text(s,encoding="utf-8")
print("EXPANDED_DESKTOP_FILE_TOOLS_OK")
