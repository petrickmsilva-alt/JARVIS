from pathlib import Path
p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''        if name == "open_application":
            app = str(args["application"]).casefold()
            result = WindowsAutomation().execute("abrir " + app)
            if result is not None:
                return result
            return self.desktop.open_application(app)
''','''        if name == "open_application":
            app = str(args["application"]).casefold().strip()
            if app in {"chrome", "google chrome", "navegador", "browser", "edge", "microsoft edge"}:
                self.browser.start()
                return "Navegador JARVIS aberto em perfil separado."
            result = WindowsAutomation().execute("abrir " + app)
            if result is not None:
                return result
            return self.desktop.open_application(app)
''')
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\browser\chrome_cdp.py")
s=p.read_text(encoding="utf-8")
s=s.replace('''          const label = (text + ' ' + (el.getAttribute('aria-label') || '')).toLowerCase();
          return {ok:true, text, type, label, tag:el.tagName};
''','''          const label = (text + ' ' + (el.getAttribute('aria-label') || '')).toLowerCase();
          const formSubmit = !!el.closest('form') && (
            el.tagName === 'BUTTON' && (!type || type === 'submit') || type === 'submit'
          );
          return {ok:true, text, type, label, tag:el.tagName, formSubmit};
''')
s=s.replace('''            info.get("type") == "submit" or any(term in label for term in SENSITIVE_ACTION)
''','''            info.get("type") == "submit" or info.get("formSubmit") or any(term in label for term in SENSITIVE_ACTION)
''')
s=s.replace('''    "assinar", "contratar", "confirmar pagamento", "submit", "delete",
''','''    "assinar", "contratar", "confirmar pagamento", "submit", "delete",
    "checkout", "pay now", "place order", "purchase", "transfer", "send",
''')
p.write_text(s,encoding="utf-8")
print("APP_AND_WEB_POLICY_OK")
