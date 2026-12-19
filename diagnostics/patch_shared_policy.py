from pathlib import Path
p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
s=s.replace("from websockets.sync.client import connect\n", "from websockets.sync.client import connect\n\nfrom automation.policy import ApprovalRequired\n")
s=s.replace('''class ApprovalRequired(BrowserAutomationError):
    """A página está prestes a executar uma ação com consequência externa."""


''','')
p.write_text(s,encoding="utf-8")
print("SHARED_POLICY_OK")
