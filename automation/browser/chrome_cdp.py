from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from websockets.sync.client import connect

from automation.policy import ApprovalRequired
from automation.redaction import redact_sensitive_text


class BrowserAutomationError(RuntimeError):
    pass


SENSITIVE_ACTION = (
    "comprar", "pagar", "finalizar pedido", "confirmar pedido", "enviar",
    "publicar", "excluir", "apagar", "remover", "cancelar", "transferir",
    "assinar", "contratar", "confirmar pagamento", "submit", "delete",
    "checkout", "pay now", "place order", "purchase", "transfer", "send",
)


def validate_web_url(url: str) -> str:
    candidate = (url or "").strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("O navegador aceita somente endereços HTTP ou HTTPS.")
    if parsed.username or parsed.password:
        raise ValueError("URLs com credenciais embutidas são bloqueadas.")
    return candidate


class ChromeCDP:
    """Controla uma instância isolada do Chrome por CDP em loopback."""

    def __init__(self, port: int = 9222, chrome_path: str | None = None):
        self.port = int(port)
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.chrome_path = Path(chrome_path) if chrome_path else Path(
            os.environ.get("PROGRAMFILES", r"C:\Program Files")
        ) / "Google" / "Chrome" / "Application" / "chrome.exe"
        self.profile_dir = (
            Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
            / "JARVIS" / "ChromeProfile"
        )

    def _json_endpoint(self, endpoint: str) -> Any:
        request = urllib.request.Request(f"{self.base_url}{endpoint}")
        with urllib.request.urlopen(request, timeout=2) as response:
            return json.loads(response.read().decode("utf-8"))

    def is_running(self) -> bool:
        try:
            self._json_endpoint("/json/version")
            return True
        except (OSError, urllib.error.URLError, TimeoutError, ValueError):
            return False

    def start(self, url: str = "about:blank", timeout: float = 12.0) -> None:
        target = validate_web_url(url) if url != "about:blank" else url
        if self.is_running():
            if target != "about:blank":
                self.navigate(target)
            return
        if not self.chrome_path.is_file():
            raise BrowserAutomationError("Google Chrome não foi encontrado.")
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        args = [
            str(self.chrome_path),
            "--remote-debugging-address=127.0.0.1",
            f"--remote-debugging-port={self.port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={self.profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            target,
        ]
        subprocess.Popen(args, shell=False, close_fds=True)
        deadline = time.monotonic() + max(1.0, timeout)
        while time.monotonic() < deadline:
            if self.is_running():
                return
            time.sleep(0.2)
        raise BrowserAutomationError("O Chrome não iniciou o endpoint de automação no tempo esperado.")

    def _page_target(self) -> dict[str, Any]:
        try:
            targets = self._json_endpoint("/json/list")
        except Exception as exc:
            raise BrowserAutomationError("O navegador JARVIS não está iniciado.") from exc
        pages = [item for item in targets if item.get("type") == "page" and item.get("webSocketDebuggerUrl")]
        if not pages:
            raise BrowserAutomationError("Nenhuma aba controlável foi encontrada.")
        return pages[0]

    def _command(self, method: str, params: dict[str, Any] | None = None, timeout: float = 8.0) -> dict[str, Any]:
        target = self._page_target()
        with connect(
            target["webSocketDebuggerUrl"],
            open_timeout=5,
            close_timeout=2,
            max_size=2_000_000,
            origin="http://localhost",
        ) as socket:
            socket.send(json.dumps({"id": 1, "method": method, "params": params or {}}))
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                message = json.loads(socket.recv(timeout=max(0.1, deadline-time.monotonic())))
                if message.get("id") != 1:
                    continue
                if "error" in message:
                    raise BrowserAutomationError("Falha na comunicação com o Chrome DevTools.")
                return message.get("result", {})
        raise BrowserAutomationError("Tempo limite ao aguardar resposta do navegador.")

    def _evaluate(self, expression: str, timeout: float = 8.0) -> Any:
        result = self._command("Runtime.evaluate", {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True,
            "userGesture": True,
        }, timeout)
        remote = result.get("result", {})
        if remote.get("subtype") == "error":
            raise BrowserAutomationError("A página recusou a operação solicitada.")
        return remote.get("value")

    def navigate(self, url: str) -> str:
        safe_url = validate_web_url(url)
        self._command("Page.enable", {})
        self._command("Page.navigate", {"url": safe_url})
        return "Navegação iniciada."

    def snapshot(self, max_chars: int = 16000) -> dict[str, Any]:
        limit = max(1000, min(int(max_chars), 20000))
        expression = """(() => {
          const links = Array.from(document.querySelectorAll('a[href]')).slice(0,80).map((a,i) => {
            a.setAttribute('data-jarvis-link-index', String(i));
            return {
            selector: '[data-jarvis-link-index="' + i + '"]',
            text: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0,180),
            href: a.href
          }; });
          const buttons = Array.from(document.querySelectorAll('button,input[type=button],input[type=submit]')).slice(0,60).map((b,i) => {
            b.setAttribute('data-jarvis-button-index', String(i));
            return {
            selector: '[data-jarvis-button-index="' + i + '"]',
            text: (b.innerText || b.value || b.getAttribute('aria-label') || '').trim().slice(0,120),
            type: (b.getAttribute('type') || '').toLowerCase(),
            disabled: !!b.disabled
          }; });
          const fields = Array.from(document.querySelectorAll('input:not([type=password]):not([type=hidden]):not([type=file]),textarea,[contenteditable=true]')).slice(0,50).map((el,i) => {
            el.setAttribute('data-jarvis-field-index', String(i));
            return {
            selector: '[data-jarvis-field-index="' + i + '"]',
            name: el.getAttribute('name') || '',
            id: el.id || '',
            type: el.getAttribute('type') || '',
            placeholder: el.getAttribute('placeholder') || '',
            label: el.getAttribute('aria-label') || ''
          }; });
          return {
            title: document.title || '',
            url: location.href,
            text: (document.body ? document.body.innerText : '').slice(0, %d),
            links, buttons, fields
          };
        })()""" % limit
        value = self._evaluate(expression)
        if not isinstance(value, dict):
            raise BrowserAutomationError("Não foi possível interpretar o conteúdo da página.")
        value["text"] = redact_sensitive_text(value.get("text", ""))
        value["url"] = redact_sensitive_text(value.get("url", ""))
        for link in value.get("links", []):
            link["href"] = redact_sensitive_text(link.get("href", ""))
        return value

    def click(self, selector: str, *, confirmed: bool = False) -> str:
        selector_json = json.dumps((selector or "").strip())
        if selector_json == '""':
            raise ValueError("Informe um seletor CSS.")
        expression = """(() => {
          const el = document.querySelector(%s);
          if (!el) return {ok:false, reason:'not_found'};
          const text = ((el.innerText || el.value || el.getAttribute('aria-label') || '') + '').trim();
          const type = (el.getAttribute('type') || '').toLowerCase();
          const label = (text + ' ' + (el.getAttribute('aria-label') || '')).toLowerCase();
          const formSubmit = !!el.closest('form') && (
            el.tagName === 'BUTTON' && (!type || type === 'submit') || type === 'submit'
          );
          return {ok:true, text, type, label, tag:el.tagName, formSubmit};
        })()""" % selector_json
        info = self._evaluate(expression)
        if not isinstance(info, dict) or not info.get("ok"):
            raise BrowserAutomationError("O elemento solicitado não foi encontrado.")
        label = info.get("label", "")
        if not confirmed and (
            info.get("type") == "submit" or info.get("formSubmit") or any(term in label for term in SENSITIVE_ACTION)
        ):
            raise ApprovalRequired("A página indica uma ação externa ou irreversível; é necessária confirmação explícita.")
        self._evaluate(f"document.querySelector({selector_json}).click(); 'clicked'")
        return str(info.get("text") or info.get("tag") or "Elemento acionado.")

    def fill(self, selector: str, value: str) -> str:
        selector_json = json.dumps((selector or "").strip())
        value_json = json.dumps(str(value))
        if selector_json == '""':
            raise ValueError("Informe um seletor CSS.")
        expression = """(() => {
          const el = document.querySelector(%s);
          if (!el) return {ok:false, reason:'not_found'};
          const type = (el.getAttribute('type') || '').toLowerCase();
          const identity = [el.name, el.id, el.placeholder, el.getAttribute('aria-label')].join(' ').toLowerCase();
          if (type === 'password' || type === 'file' || type === 'hidden' || /(password|passcode|card|cvv|cvc|security|bank|account|token|otp|verification|pin)/.test(identity)) return {ok:false, reason:'restricted'};
          if (!(el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement || el.isContentEditable)) return {ok:false, reason:'not_editable'};
          const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value')?.set;
          if (setter && 'value' in el) setter.call(el, %s);
          else el.textContent = %s;
          el.dispatchEvent(new Event('input', {bubbles:true}));
          el.dispatchEvent(new Event('change', {bubbles:true}));
          return {ok:true};
        })()""" % (selector_json, value_json, value_json)
        result = self._evaluate(expression)
        if not isinstance(result, dict) or not result.get("ok"):
            reason = result.get("reason") if isinstance(result, dict) else "unknown"
            raise BrowserAutomationError(f"Campo não preenchido ({reason}).")
        return "Campo preenchido; o formulário não foi enviado."


def open_jarvis_browser(url: str = "about:blank") -> str:
    browser = ChromeCDP()
    browser.start(url)
    return "Navegador JARVIS iniciado em perfil separado."
