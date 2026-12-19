from pathlib import Path
p=Path(r"C:\JARVIS\automation\windows\desktop.py")
s=p.read_text(encoding="utf-8")
s=s.replace("import win32com.client\n", "import win32com.client\nimport pythoncom\n")
s=s.replace('    "win+e": "^{ESC}e",\n','')
s=s.replace('''        win32com.client.Dispatch("WScript.Shell").SendKeys(sequence)
        return f"Teclas enviadas: {key}."
''','''        pythoncom.CoInitialize()
        try:
            win32com.client.Dispatch("WScript.Shell").SendKeys(sequence)
        finally:
            pythoncom.CoUninitialize()
        return f"Teclas enviadas: {key}."
''')
s=s.replace('''        win32com.client.Dispatch("WScript.Shell").SendKeys(escaped, 0)
        return f"Texto digitado ({len(text)} caracteres)."
''','''        pythoncom.CoInitialize()
        try:
            win32com.client.Dispatch("WScript.Shell").SendKeys(escaped, 0)
        finally:
            pythoncom.CoUninitialize()
        return f"Texto digitado ({len(text)} caracteres)."
''')
p.write_text(s,encoding="utf-8")
print("DESKTOP_COM_PATCH_OK")
