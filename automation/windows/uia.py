from __future__ import annotations

from typing import Any

import uiautomation as auto

from automation.policy import ApprovalRequired

SENSITIVE_LABELS = (
    "senha", "password", "cartao", "cartão", "cvv", "cvc", "pagamento",
    "comprar", "pagar", "finalizar", "enviar", "excluir", "apagar",
    "transferir", "assinar", "confirmar pedido",
)


class UIAutomationError(RuntimeError):
    pass


class WindowsUIAutomation:
    """Automação semântica de controles Windows via Microsoft UI Automation."""

    @staticmethod
    def _sensitive(label: str) -> bool:
        value = (label or "").casefold()
        return any(term in value for term in SENSITIVE_LABELS)

    def _window(self, title: str):
        query = (title or "").strip()
        if not query:
            raise ValueError("Informe o título da janela.")
        window = auto.WindowControl(
            searchFromControl=auto.GetRootControl(),
            searchDepth=3,
            searchInterval=0.2,
            SubName=query,
        )
        if not window.Exists(maxSearchSeconds=2, searchIntervalSeconds=0.2):
            raise UIAutomationError("Janela não encontrada.")
        return window

    def list_windows(self) -> list[dict[str, Any]]:
        result = []
        root = auto.GetRootControl()
        for control in root.GetChildren():
            try:
                if control.ControlTypeName != "WindowControl":
                    continue
                if not control.Name:
                    continue
                result.append({
                    "title": control.Name[:180],
                    "class_name": control.ClassName,
                    "process_id": int(control.ProcessId or 0),
                    "enabled": bool(control.IsEnabled),
                })
            except Exception:
                continue
        return result[:100]

    def inspect_window(self, title: str, max_depth: int = 4) -> list[dict[str, Any]]:
        window = self._window(title)
        depth_limit = max(1, min(int(max_depth), 6))
        controls: list[dict[str, Any]] = []

        def walk(parent, depth: int):
            if depth > depth_limit or len(controls) >= 250:
                return
            try:
                children = parent.GetChildren()
            except Exception:
                return
            for child in children:
                if len(controls) >= 250:
                    break
                try:
                    name = (child.Name or "").strip()
                    controls.append({
                        "type": child.ControlTypeName,
                        "name": name[:160],
                        "automation_id": (child.AutomationId or "")[:100],
                        "enabled": bool(child.IsEnabled),
                        "offscreen": bool(child.IsOffscreen),
                    })
                    walk(child, depth + 1)
                except Exception:
                    continue

        walk(window, 1)
        return controls

    def click_control(self, window_title: str, control_name: str, *, confirmed: bool = False) -> str:
        window = self._window(window_title)
        name = (control_name or "").strip()
        if not name:
            raise ValueError("Informe o nome do controle.")
        if self._sensitive(name) and not confirmed:
            raise ApprovalRequired(f"Confirme o acionamento do controle sensível: {name}.")
        control = auto.Control(
            searchFromControl=window,
            searchDepth=8,
            searchInterval=0.2,
            SubName=name,
        )
        if not control.Exists(maxSearchSeconds=2, searchIntervalSeconds=0.2):
            raise UIAutomationError("Controle não encontrado.")
        if not control.IsEnabled or control.IsOffscreen:
            raise UIAutomationError("Controle desabilitado ou fora da tela.")
        control.Click()
        return f"Controle acionado: {control.Name or name}."

    def type_into_control(self, window_title: str, control_name: str, text: str) -> str:
        window = self._window(window_title)
        name = (control_name or "").strip()
        value = str(text)
        if len(value) > 12000:
            raise ValueError("Texto excede o limite de 12.000 caracteres.")
        control = auto.Control(
            searchFromControl=window,
            searchDepth=8,
            searchInterval=0.2,
            SubName=name,
        )
        if not control.Exists(maxSearchSeconds=2, searchIntervalSeconds=0.2):
            raise UIAutomationError("Campo não encontrado.")
        identity = " ".join((name, control.AutomationId or "", control.HelpText or ""))
        if self._sensitive(identity):
            raise UIAutomationError("Campos de autenticação ou pagamento não recebem preenchimento automatizado.")
        if control.ControlTypeName not in {"EditControl", "ComboBoxControl"}:
            raise UIAutomationError("O controle selecionado não é um campo de edição.")
        if not control.IsEnabled or control.IsOffscreen:
            raise UIAutomationError("Campo desabilitado ou fora da tela.")
        control.SetFocus()
        auto.SendKeys(value, interval=0.001, waitTime=0, charMode=True)
        return f"Texto inserido no campo {control.Name or name}."
