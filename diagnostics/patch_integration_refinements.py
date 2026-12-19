from pathlib import Path
p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''    def start(self, url: str = "about:blank", timeout: float = 12.0) -> None:
        if self.is_running():
            return
        target = validate_web_url(url) if url != "about:blank" else url
''','''    def start(self, url: str = "about:blank", timeout: float = 12.0) -> None:
        target = validate_web_url(url) if url != "about:blank" else url
        if self.is_running():
            if target != "about:blank":
                self.navigate(target)
            return
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\windows\uia.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        if self._sensitive(name):
            raise UIAutomationError("Campos de autenticação ou pagamento não recebem preenchimento automatizado.")
        control = auto.Control(
''','''        control = auto.Control(
''')
s=s.replace('''        if not control.Exists(maxSearchSeconds=2, searchIntervalSeconds=0.2):
            raise UIAutomationError("Campo não encontrado.")
        if control.ControlTypeName not in {"EditControl", "ComboBoxControl"}:
''','''        if not control.Exists(maxSearchSeconds=2, searchIntervalSeconds=0.2):
            raise UIAutomationError("Campo não encontrado.")
        identity = " ".join((name, control.AutomationId or "", control.HelpText or ""))
        if self._sensitive(identity):
            raise UIAutomationError("Campos de autenticação ou pagamento não recebem preenchimento automatizado.")
        if control.ControlTypeName not in {"EditControl", "ComboBoxControl"}:
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\voice\gui_worker.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        confirmations = {"confirmo", "confirmar", "sim autorizo", "pode executar", "autorizo"}
        cancellations = {"cancela", "cancelar", "não autorizo", "nao autorizo"}
''','''        confirmations = {"confirmo", "confirmar", "sim", "pode", "pode sim", "sim pode", "sim autorizo", "pode executar", "autorizo"}
        cancellations = {"cancela", "cancelar", "cancela acao", "cancelar acao", "não autorizo", "nao autorizo", "não", "nao"}
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\interface\views\main_window.py")
s=p.read_text(encoding="utf-8")
s=s.replace("        self.resize(760, 820)\n        self.setMinimumSize(640, 700)","        self.resize(700, 720)\n        self.setMinimumSize(560, 620)")
s=s.replace('''        elif "consultando" in normalized or "respondeu" in normalized or "inicializando" in normalized:
            self.voice_orb.set_state("thinking")
''','''        elif any(token in normalized for token in ("consultando", "respondeu", "inicializando", "planejando", "executando", "tarefa", "aguardando confirmação")):
            self.voice_orb.set_state("thinking")
''')
p.write_text(s,encoding="utf-8")
print("INTEGRATION_REFINEMENTS_OK")
