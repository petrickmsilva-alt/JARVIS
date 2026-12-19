from __future__ import annotations

import os
import unicodedata
import time
from pathlib import Path
from typing import Any

import win32api
import win32con
import win32gui
import win32com.client
import pythoncom


class DesktopAutomationError(RuntimeError):
    pass


KEY_COMBINATIONS = {
    "enter": "{ENTER}",
    "esc": "{ESC}",
    "escape": "{ESC}",
    "tab": "{TAB}",
    "space": " ",
    "f5": "{F5}",
    "ctrl+l": "^l",
    "ctrl+a": "^a",
    "ctrl+c": "^c",
    "ctrl+v": "^v",
    "ctrl+x": "^x",
    "ctrl+w": "^w",
    "ctrl+t": "^t",
    "ctrl+shift+t": "^+t",
    "ctrl+shift+n": "^+n",
    "ctrl+shift+esc": "^+{ESC}",
    "alt+tab": "%{TAB}",
    "alt+f4": "%{F4}",
}

_LITERAL_SENDKEYS = {
    "+": "{+}", "^": "{^}", "%": "{%}", "~": "{~}",
    "(": "{(}", ")": "{)}", "{": "{{}", "}": "{}}",
}


class WindowsDesktop:
    """Automação de interface por APIs do Windows; não executa comandos de shell."""

    def list_windows(self, include_untitled: bool = False) -> list[dict[str, Any]]:
        windows: list[dict[str, Any]] = []

        def collect(hwnd, _extra):
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd).strip()
            if not title and not include_untitled:
                return
            try:
                left, top, right, bottom = win32gui.GetWindowRect(hwnd)
                _, pid = win32gui.GetWindowThreadProcessId(hwnd)
            except win32gui.error:
                return
            windows.append({
                "handle": int(hwnd),
                "title": title,
                "pid": int(pid),
                "rect": [left, top, right, bottom],
            })

        win32gui.EnumWindows(collect, None)
        return windows

    def focus_window(self, title_query: str) -> str:
        query = (title_query or "").strip().casefold()
        if not query:
            raise ValueError("Informe parte do título da janela.")
        matches = [item for item in self.list_windows() if query in item["title"].casefold()]
        if not matches:
            raise DesktopAutomationError("Nenhuma janela corresponde ao nome informado.")
        hwnd = matches[0]["handle"]
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except win32gui.error as exc:
            raise DesktopAutomationError("O Windows não permitiu trazer a janela para frente.") from exc
        time.sleep(0.12)
        return matches[0]["title"]

    def press_keys(self, combination: str) -> str:
        key = (combination or "").strip().casefold().replace(" ", "")
        sequence = KEY_COMBINATIONS.get(key)
        if sequence is None:
            raise ValueError("Combinação de teclas não autorizada.")
        pythoncom.CoInitialize()
        try:
            win32com.client.Dispatch("WScript.Shell").SendKeys(sequence)
        finally:
            pythoncom.CoUninitialize()
        return f"Teclas enviadas: {key}."

    def type_text(self, text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("O texto precisa ser uma string.")
        if len(text) > 12000:
            raise ValueError("Texto excede o limite de 12.000 caracteres por operação.")
        escaped = "".join(_LITERAL_SENDKEYS.get(char, char) for char in text)
        pythoncom.CoInitialize()
        try:
            win32com.client.Dispatch("WScript.Shell").SendKeys(escaped, 0)
        finally:
            pythoncom.CoUninitialize()
        return f"Texto digitado ({len(text)} caracteres)."

    def click(self, x: int, y: int, button: str = "left") -> str:
        if button not in {"left", "right"}:
            raise ValueError("Somente clique esquerdo ou direito são permitidos.")
        width = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
        height = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
        if not (0 <= int(x) < width and 0 <= int(y) < height):
            raise ValueError("Coordenadas fora da área visível da tela.")
        win32api.SetCursorPos((int(x), int(y)))
        if button == "left":
            down, up = win32con.MOUSEEVENTF_LEFTDOWN, win32con.MOUSEEVENTF_LEFTUP
        else:
            down, up = win32con.MOUSEEVENTF_RIGHTDOWN, win32con.MOUSEEVENTF_RIGHTUP
        win32api.mouse_event(down, 0, 0, 0, 0)
        win32api.mouse_event(up, 0, 0, 0, 0)
        return f"Clique {button} executado em ({int(x)}, {int(y)})."

    @staticmethod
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

    def open_path(self, path: str) -> str:
        target = Path(path).expanduser()
        if not target.exists():
            raise FileNotFoundError("O caminho informado não existe.")
        os.startfile(str(target.resolve()))
        return "Caminho aberto no Windows."
