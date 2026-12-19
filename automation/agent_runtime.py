from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

from automation.browser.chrome_cdp import ChromeCDP
from automation.policy import ApprovalRequired
from automation.open_agent_bridge import OpenAgentBridge
from automation.redaction import redact_sensitive_text
from automation.windows.desktop import WindowsDesktop
from automation.windows.uia import WindowsUIAutomation
from core.services.windows_automation import WindowsAutomation


class AgentRuntime:
    """Ferramentas locais do JARVIS com validação e confirmação por ação."""

    TOOL_DEFINITIONS = [
        {"type": "function", "function": {"name": "agent_web_task", "description": "Delegar pesquisa e navegação web ao OpenAgent com Browser Use. Sempre exige confirmação explícita antes de abrir o navegador e executar a tarefa.", "parameters": {"type": "object", "properties": {"task": {"type": "string", "minLength": 1, "maxLength": 4000}}, "required": ["task"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "agent_computer_task", "description": "Delegar uma tarefa de controle visual do Windows ao OpenAgent com UI-TARS. Sempre exige confirmação explícita do Diretor antes de controlar mouse e teclado.", "parameters": {"type": "object", "properties": {"task": {"type": "string", "minLength": 1, "maxLength": 4000}}, "required": ["task"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "software_search", "description": "Pesquisa programas no catálogo comunitário do Windows Package Manager (winget). Use antes de qualquer instalação e mostre nome, ID e versão encontrados.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 100}}, "required": ["query"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "software_install", "description": "Instala um pacote pelo ID exato retornado por software_search. Sempre exige confirmação explícita; não aceita termos de licença do pacote automaticamente e não realiza pagamentos.", "parameters": {"type": "object", "properties": {"package_id": {"type": "string", "minLength": 2, "maxLength": 128}}, "required": ["package_id"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "open_application", "description": "Abre um aplicativo conhecido pelo Windows ou um atalho instalado no menu Iniciar. Não executa comandos ou argumentos arbitrários.", "parameters": {"type": "object", "properties": {"application": {"type": "string", "minLength": 1, "maxLength": 120}}, "required": ["application"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_open", "description": "Inicia o Chrome controlado pelo JARVIS em um perfil separado.", "parameters": {"type": "object", "properties": {"url": {"type": "string", "description": "URL HTTP/HTTPS ou about:blank"}}, "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_search", "description": "Pesquisa um assunto na web usando o navegador do JARVIS.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_navigate", "description": "Navega para um endereço HTTP ou HTTPS no navegador JARVIS.", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_read_page", "description": "Lê o título, texto, links e botões da página aberta.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_click", "description": "Aciona um elemento por seletor CSS. Ações de compra, pagamento, envio, exclusão ou confirmação exigem aprovação do Diretor.", "parameters": {"type": "object", "properties": {"selector": {"type": "string"}}, "required": ["selector"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "browser_fill", "description": "Preenche um campo de texto comum. Campos de senha, cartão e autenticação são bloqueados.", "parameters": {"type": "object", "properties": {"selector": {"type": "string"}, "value": {"type": "string"}}, "required": ["selector", "value"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_list_windows", "description": "Lista as janelas abertas no Windows.", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_focus_window", "description": "Traz uma janela existente para primeiro plano pelo título.", "parameters": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_close_window", "description": "Fecha uma janela específica pelo título. Use quando o Diretor disser fechar, encerrar, sair, dispensar, mandar embora ou equivalentes coloquiais. Sempre solicita confirmação explícita antes de enviar Alt+F4; nunca salva nem descarta alterações automaticamente.", "parameters": {"type": "object", "properties": {"title": {"type": "string", "minLength": 1, "maxLength": 200}}, "required": ["title"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_inspect_window", "description": "Inspeciona controles e textos de uma janela do Windows.", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "depth": {"type": "integer", "minimum": 1, "maximum": 6}}, "required": ["title"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_click_control", "description": "Clica em um controle identificado pelo nome em uma janela.", "parameters": {"type": "object", "properties": {"window_title": {"type": "string"}, "control_name": {"type": "string"}}, "required": ["window_title", "control_name"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_type_into_control", "description": "Digita texto em um campo comum identificado pelo nome.", "parameters": {"type": "object", "properties": {"window_title": {"type": "string"}, "control_name": {"type": "string"}, "text": {"type": "string"}}, "required": ["window_title", "control_name", "text"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "computer_press_keys", "description": "Envia uma combinação de teclas da lista segura.", "parameters": {"type": "object", "properties": {"combination": {"type": "string", "enum": ["enter", "esc", "tab", "space", "f5", "ctrl+l", "ctrl+a", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+w", "ctrl+t", "ctrl+shift+t", "ctrl+shift+n", "ctrl+shift+esc", "alt+tab", "alt+f4"]}}, "required": ["combination"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_list", "description": "Lista arquivos e pastas em um caminho local.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_search", "description": "Pesquisa nomes de arquivos e pastas dentro de uma pasta.", "parameters": {"type": "object", "properties": {"root": {"type": "string"}, "query": {"type": "string"}}, "required": ["root", "query"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_copy", "description": "Copia um arquivo local. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"source": {"type": "string"}, "destination": {"type": "string"}}, "required": ["source", "destination"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_move", "description": "Move um arquivo local. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"source": {"type": "string"}, "destination": {"type": "string"}}, "required": ["source", "destination"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_read_text", "description": "Lê um arquivo de texto local que não contenha credenciais.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_create_folder", "description": "Cria uma pasta local.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_write_text", "description": "Cria ou substitui um arquivo de texto. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "filesystem_delete", "description": "Exclui um arquivo local. Sempre exige confirmação explícita.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"], "additionalProperties": False}}},
    ]

    SECRET_PARTS = {".env", ".ssh", "credentials", "credential", "secrets", "secret", "id_rsa", "id_ed25519", "password", "token", "apikey", "api_key"}
    PROTECTED_ROOTS = {
        Path("C:/Windows"),
        Path("C:/Program Files"),
        Path("C:/Program Files (x86)"),
        Path("C:/ProgramData"),
    }

    def __init__(self):
        self.browser = ChromeCDP()
        self.desktop = WindowsDesktop()
        self.uia = WindowsUIAutomation()
        self.pending_action: tuple[str, dict[str, Any]] | None = None
        self.open_agent: OpenAgentBridge | None = None
        self._winget_packages: dict[str, dict[str, str]] = {}

    @classmethod
    def _path(cls, value: str) -> Path:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Caminho local inválido.")
        path = Path(value).expanduser().resolve(strict=False)
        parts = {part.casefold() for part in path.parts}
        sensitive = any(
            part in cls.SECRET_PARTS
            or part.startswith(".env")
            or any(token in part for token in ("credential", "password", "private_key", "api_key"))
            for part in parts
        )
        if sensitive:
            raise PermissionError("Acesso automatizado a arquivos de credenciais foi bloqueado.")
        return path

    @classmethod
    def _assert_writable(cls, path: Path) -> None:
        normalized = str(path).casefold()
        for root in cls.PROTECTED_ROOTS:
            if normalized == str(root).casefold() or normalized.startswith(str(root).casefold() + "\\"):
                raise PermissionError("Alterações automatizadas em diretórios críticos do Windows estão bloqueadas.")
        if path == Path(path.anchor):
            raise PermissionError("Não é permitido alterar a raiz de uma unidade.")

    def configure_subagents(self, settings: Any, logger: Any = None) -> None:
        """Configura subagentes pelo mesmo provedor ativo do cérebro principal."""
        provider = getattr(settings, "ai_provider", "")
        if provider == "groq" and getattr(settings, "groq_api_key", ""):
            self.open_agent = OpenAgentBridge(
                api_key=settings.groq_api_key,
                model=settings.groq_model,
                base_url="https://api.groq.com/openai/v1",
                logger=logger,
            )
        elif provider == "openai" and getattr(settings, "openai_api_key", ""):
            self.open_agent = OpenAgentBridge(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                logger=logger,
            )
        else:
            self.open_agent = None

    def tool_definitions(self) -> list[dict[str, Any]]:
        return self.TOOL_DEFINITIONS

    def _dispatch(self, name: str, args: dict[str, Any], confirmed: bool = False) -> Any:
        if name in {"agent_web_task", "agent_computer_task"}:
            if self.open_agent is None or not self.open_agent.available():
                raise RuntimeError("OpenAgent não está disponível; verifique a instalação e o provedor configurado.")
            task = str(args.get("task", "")).strip()
            if not task or len(task) > 4000:
                raise ValueError("A tarefa do subagente é inválida ou excede 4.000 caracteres.")
            if not confirmed:
                if name == "agent_computer_task":
                    message = (
                        "Confirme o controle visual do Windows pelo UI-TARS. "
                        "O agente poderá observar a tela e usar mouse/teclado; "
                        "não poderá executar operações financeiras, envios ou exclusões."
                    )
                else:
                    message = (
                        "Confirme a delegação da pesquisa/navegação web ao OpenAgent + Browser Use. "
                        "O agente poderá abrir páginas, ler conteúdo e interagir com links; "
                        "não poderá autenticar, enviar formulários, concluir transações ou excluir dados."
                    )
                raise ApprovalRequired(message)
            if name == "agent_web_task":
                self.browser.start()
            return self.open_agent.run_task(
                task,
                computer=(name == "agent_computer_task"),
                approved=True,
            )

        if name == "software_search":
            query = str(args.get("query", "")).strip()
            if not query or len(query) > 100:
                raise ValueError("Consulta de programa inválida.")
            winget = shutil.which("winget.exe") or shutil.which("winget")
            if not winget:
                raise RuntimeError("Windows Package Manager (winget) não está instalado.")
            completed = subprocess.run(
                [
                    winget, "search", "--query", query, "--source", "winget",
                    "--count", "10", "--output-locale", "en-US",
                    "--accept-source-agreements", "--disable-interactivity",
                ],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=60, check=False, shell=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            output = redact_sensitive_text((completed.stdout or "") + "\n" + (completed.stderr or ""))
            if completed.returncode != 0:
                raise RuntimeError("winget search falhou: " + output[-1800:].strip())
            packages = []
            for line in output.splitlines():
                columns = re.split(r"\s{2,}", line.strip())
                if len(columns) < 3:
                    continue
                package_id = columns[1].strip()
                if package_id.casefold() in {"id", "—", "--"}:
                    continue
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{1,127}", package_id):
                    continue
                package = {
                    "name": columns[0].strip(),
                    "id": package_id,
                    "version": columns[2].strip(),
                    "match": columns[3].strip() if len(columns) > 3 else "",
                }
                packages.append(package)
                self._winget_packages[package_id.casefold()] = package
            if len(self._winget_packages) > 100:
                self._winget_packages = dict(list(self._winget_packages.items())[-100:])
            return {
                "source": "winget",
                "query": query,
                "packages": packages[:10],
                "message": "Escolha o ID exato. A instalação sempre exigirá confirmação.",
                "raw": output[-5000:],
            }

        if name == "software_install":
            package_id = str(args.get("package_id", "")).strip()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{1,127}", package_id):
                raise ValueError("ID de pacote inválido.")
            package = self._winget_packages.get(package_id.casefold())
            if not package:
                raise ValueError("Pesquise primeiro com software_search e use um ID retornado pelo catálogo winget.")
            winget = shutil.which("winget.exe") or shutil.which("winget")
            if not winget:
                raise RuntimeError("Windows Package Manager (winget) não está instalado.")
            if not confirmed:
                details = subprocess.run(
                    [
                        winget, "show", "--id", package["id"], "--exact",
                        "--source", "winget", "--accept-source-agreements",
                        "--disable-interactivity", "--output-locale", "en-US",
                    ],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=60, check=False, shell=False,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                detail_text = redact_sensitive_text(details.stdout or details.stderr or "")
                if details.returncode != 0:
                    raise RuntimeError("Não foi possível validar os detalhes do pacote: " + detail_text[-1600:])
                summary = "\n".join(detail_text.splitlines()[:24])[:1800]
                raise ApprovalRequired(
                    f"Confirme instalar {package['name']} ({package['id']}), versão {package['version']}, "
                    "a partir da fonte winget. Confira o editor e a licença abaixo. O JARVIS não fará compras "
                    "nem aceitará automaticamente termos de licença do pacote. Se o programa exigir pagamento, cancele.\n"
                    + summary
                )
            completed = subprocess.run(
                [
                    winget, "install", "--id", package["id"], "--exact",
                    "--source", "winget", "--accept-source-agreements",
                    "--disable-interactivity",
                ],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=900, check=False, shell=False,
            )
            output = redact_sensitive_text((completed.stdout or "") + "\n" + (completed.stderr or ""))
            if completed.returncode != 0:
                raise RuntimeError(
                    f"winget não concluiu a instalação de {package['name']} "
                    f"(código {completed.returncode}): {output[-2200:].strip()}"
                )
            return f"winget concluiu a instalação de {package['name']} ({package['id']}).\n{output[-1600:].strip()}"

        if name == "open_application":
            app = str(args["application"]).casefold().strip()
            if app in {"chrome", "google chrome", "navegador", "browser", "edge", "microsoft edge"}:
                self.browser.start()
                return "Navegador JARVIS aberto em perfil separado."
            result = WindowsAutomation().execute("abrir " + app)
            if result is not None:
                return result
            return self.desktop.open_application(app)

        if name == "browser_open":
            url = str(args.get("url") or "about:blank")
            self.browser.start(url)
            return "Chrome do JARVIS aberto em perfil isolado."

        if name == "browser_search":
            query = str(args["query"]).strip()
            if not query or len(query) > 500:
                raise ValueError("Consulta de pesquisa vazia ou extensa demais.")
            self.browser.start("https://www.google.com/search?q=" + quote_plus(query))
            return "Pesquisa aberta no navegador JARVIS."

        if name == "browser_navigate":
            if not self.browser.is_running():
                self.browser.start()
            return self.browser.navigate(str(args["url"]))

        if name == "browser_read_page":
            if not self.browser.is_running():
                raise RuntimeError("O navegador JARVIS ainda não está aberto.")
            return self.browser.snapshot()

        if name == "browser_click":
            if not self.browser.is_running():
                raise RuntimeError("O navegador JARVIS ainda não está aberto.")
            return self.browser.click(str(args["selector"]), confirmed=confirmed)

        if name == "browser_fill":
            if not self.browser.is_running():
                raise RuntimeError("O navegador JARVIS ainda não está aberto.")
            return self.browser.fill(str(args["selector"]), str(args["value"]))

        if name == "computer_list_windows":
            return self.uia.list_windows()

        if name == "computer_focus_window":
            return self.desktop.focus_window(str(args["title"]))

        if name == "computer_close_window":
            title = str(args.get("title", "")).strip()
            if not title or len(title) > 200:
                raise ValueError("Título da janela inválido.")
            matches = [item for item in self.desktop.list_windows() if title.casefold() in item["title"].casefold()]
            if not matches:
                raise RuntimeError(f"Não encontrei uma janela aberta correspondente a: {title}.")
            if len(matches) > 1:
                names = ", ".join(item["title"] for item in matches[:5])
                raise RuntimeError(f"Encontrei várias janelas correspondentes: {names}. Especifique qual deseja fechar.")
            if not confirmed:
                raise ApprovalRequired(f"Confirme o fechamento da janela ‘{matches[0]['title']}’. Se houver alterações não salvas, o Windows poderá apresentar outra pergunta; não salvarei nem descartarei nada automaticamente.")
            actual_title = matches[0]["title"]
            self.desktop.focus_window(actual_title)
            self.desktop.press_keys("alt+f4")
            remaining = [item for item in self.desktop.list_windows() if actual_title.casefold() in item["title"].casefold()]
            if remaining:
                return f"Solicitei o fechamento de ‘{actual_title}’, mas a janela continua presente. Pode haver uma confirmação do próprio aplicativo; nenhuma opção foi escolhida automaticamente."
            return f"Janela ‘{actual_title}’ fechada."

        if name == "computer_inspect_window":
            return self.uia.inspect_window(str(args["title"]), int(args.get("depth", 4)))

        if name == "computer_click_control":
            return self.uia.click_control(
                str(args["window_title"]), str(args["control_name"]), confirmed=confirmed
            )

        if name == "computer_type_into_control":
            return self.uia.type_into_control(
                str(args["window_title"]), str(args["control_name"]), str(args["text"])
            )

        if name == "computer_press_keys":
            combination = str(args["combination"]).casefold()
            if combination in {"enter", "alt+f4", "ctrl+w", "ctrl+x"} and not confirmed:
                raise ApprovalRequired(f"Confirme o envio da combinação {combination}.")
            return self.desktop.press_keys(combination)

        if name == "filesystem_list":
            path = self._path(str(args["path"]))
            if not path.is_dir():
                raise NotADirectoryError("A pasta informada não existe.")
            return [
                {"name": item.name, "type": "directory" if item.is_dir() else "file"}
                for item in sorted(path.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.casefold()))
                if not item.name.casefold().startswith(".env")
                and not any(token in item.name.casefold() for token in ("password", "credential", "private_key", "api_key"))
            ][:150]

        if name == "filesystem_read_text":
            path = self._path(str(args["path"]))
            if not path.is_file():
                raise FileNotFoundError("Arquivo não encontrado.")
            allowed_extensions = {".txt", ".md", ".json", ".csv", ".log", ".ini", ".cfg", ".py", ".ps1", ".bat", ".cmd", ".html", ".css", ".js", ".xml", ".yaml", ".yml", ".toml"}
            if path.suffix.casefold() not in allowed_extensions:
                raise ValueError("Tipo de arquivo não textual ou não suportado para leitura.")
            if path.stat().st_size > 100_000:
                raise ValueError("Arquivo excede o limite de leitura de 100 KB.")
            content = path.read_text(encoding="utf-8", errors="replace")[:50_000]
            return redact_sensitive_text(content)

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
            path = self._path(str(args["path"]))
            self._assert_writable(path)
            path.mkdir(parents=True, exist_ok=True)
            return "Pasta criada ou já existente."

        if name == "filesystem_write_text":
            path = self._path(str(args["path"]))
            self._assert_writable(path)
            if not confirmed:
                raise ApprovalRequired(f"Confirme a criação ou substituição do arquivo {path}.")
            content = str(args["content"])
            if len(content.encode("utf-8")) > 1_000_000:
                raise ValueError("Conteúdo excede 1 MB.")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return f"Arquivo gravado: {path.name}."

        if name == "filesystem_delete":
            path = self._path(str(args["path"]))
            self._assert_writable(path)
            if not confirmed:
                raise ApprovalRequired(f"Confirme a exclusão do arquivo {path}.")
            if not path.is_file():
                raise ValueError("Por segurança, esta operação exclui somente arquivos, não pastas.")
            path.unlink()
            return f"Arquivo excluído: {path.name}."

        raise ValueError("Ferramenta não reconhecida.")

    def execute_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if self.pending_action and name != "cancel_pending":
            return {"status": "approval_required", "message": "Há uma ação aguardando confirmação do Diretor."}
        try:
            result = self._dispatch(name, args)
            return {"status": "ok", "result": result}
        except ApprovalRequired as exc:
            self.pending_action = (name, dict(args))
            return {"status": "approval_required", "message": str(exc)}
        except Exception as exc:
            return {"status": "error", "message": f"{type(exc).__name__}: {exc}"}

    def confirm_pending(self) -> str:
        if not self.pending_action:
            return "Não há nenhuma ação aguardando confirmação."
        name, args = self.pending_action
        self.pending_action = None
        result = self._dispatch(name, args, confirmed=True)
        return str(result)

    def cancel_pending(self) -> str:
        if not self.pending_action:
            return "Não há nenhuma ação pendente."
        self.pending_action = None
        return "Ação pendente cancelada."
