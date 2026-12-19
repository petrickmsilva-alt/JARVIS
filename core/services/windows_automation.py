from __future__ import annotations

import platform
import re
import subprocess
import unicodedata
import webbrowser
from typing import Optional


class WindowsAutomation:
    """Allowlist de ações locais; nunca encaminha texto reconhecido ao shell."""

    APPLICATIONS = {
        "bloco de notas": ("notepad.exe", "Bloco de Notas"),
        "notepad": ("notepad.exe", "Bloco de Notas"),
        "calculadora": ("calc.exe", "Calculadora"),
        "calculator": ("calc.exe", "Calculadora"),
        "explorador de arquivos": ("explorer.exe", "Explorador de Arquivos"),
        "arquivos": ("explorer.exe", "Explorador de Arquivos"),
        "painel de controle": ("control.exe", "Painel de Controle"),
        "powershell": ("powershell.exe", "PowerShell"),
        "windows powershell": ("powershell.exe", "PowerShell"),
        "terminal powershell": ("powershell.exe", "PowerShell"),
    }
    BROWSER_TARGETS = {"navegador", "browser", "internet", "chrome", "google chrome", "edge", "microsoft edge"}

    @staticmethod
    def _normalize(command: str) -> str:
        raw = unicodedata.normalize("NFKD", (command or "").casefold())
        raw = "".join(ch for ch in raw if not unicodedata.combining(ch))
        raw = re.sub(r"[^a-z0-9\s]", " ", raw)
        return " ".join(raw.split())

    @classmethod
    def _resolve_target(cls, command: str) -> str | None:
        normalized = cls._normalize(command)
        # Aceita o vocativo do assistente e saudações antes do pedido.
        normalized = re.sub(r"^jarvis\s+", "", normalized)
        normalized = re.sub(r"^(?:(?:bom dia|boa tarde|boa noite|por favor)\s+)+", "", normalized)
        match = re.fullmatch(
            r"(?:abra|abrir|abre|inicie|iniciar|execute|executar|inicia)\s+(?:(?:o|a|os|as)\s+)?(.+)",
            normalized,
        )
        if not match:
            return None
        target = match.group(1).strip()
        return target if target in cls.APPLICATIONS or target in cls.BROWSER_TARGETS else None

    def execute(self, command: str) -> Optional[str]:
        target = self._resolve_target(command)
        if target is None:
            return None
        if platform.system() != "Windows":
            return "Este comando está disponível somente no Windows."

        if target in self.BROWSER_TARGETS:
            try:
                opened = webbrowser.open_new_tab("about:blank")
                return "Abrindo o navegador padrão." if opened else "Não foi possível abrir o navegador padrão."
            except Exception:
                return "Não foi possível abrir o navegador padrão."

        executable, label = self.APPLICATIONS[target]
        try:
            subprocess.Popen([executable], shell=False, close_fds=True)
            return f"Abrindo {label}."
        except OSError:
            return f"Não foi possível abrir {label}. Verifique se o aplicativo está disponível."
