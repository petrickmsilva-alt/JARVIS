from pathlib import Path
p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace("from automation.policy import ApprovalRequired\n", "from automation.policy import ApprovalRequired\nfrom automation.redaction import redact_sensitive_text\n")
s=s.replace('''            return path.read_text(encoding="utf-8", errors="replace")[:50_000]
''','''            content = path.read_text(encoding="utf-8", errors="replace")[:50_000]
            return redact_sensitive_text(content)
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
s=s.replace("from automation.policy import ApprovalRequired\n", "from automation.policy import ApprovalRequired\nfrom automation.redaction import redact_sensitive_text\n")
s=s.replace('''        if not isinstance(value, dict):
            raise BrowserAutomationError("Não foi possível interpretar o conteúdo da página.")
        return value
''','''        if not isinstance(value, dict):
            raise BrowserAutomationError("Não foi possível interpretar o conteúdo da página.")
        value["text"] = redact_sensitive_text(value.get("text", ""))
        value["url"] = redact_sensitive_text(value.get("url", ""))
        for link in value.get("links", []):
            link["href"] = redact_sensitive_text(link.get("href", ""))
        return value
''')
p.write_text(s,encoding="utf-8")
print("SECRET_REDACTION_INTEGRATED")
