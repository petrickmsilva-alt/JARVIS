from pathlib import Path
p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
a=s.index("    def _evaluate(self, expression: str, timeout: float = 8.0) -> Any:")
b=s.index("\n    def snapshot(", a)
replacement='''    def _command(self, method: str, params: dict[str, Any] | None = None, timeout: float = 8.0) -> dict[str, Any]:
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
'''
s=s[:a]+replacement+s[b:]
# remove the previous navigate implementation if it survived between block boundaries
old='''    def navigate(self, url: str) -> str:
        safe_url = validate_web_url(url)
        encoded = json.dumps(safe_url)
        result = self._evaluate(f"location.href = {encoded}; 'navigation_started'")
        return str(result or "navigation_started")

'''
s=s.replace(old,"")
p.write_text(s,encoding="utf-8")
print("CDP_NAVIGATION_PATCH_OK")
