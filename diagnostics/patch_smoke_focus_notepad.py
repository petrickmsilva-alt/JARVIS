from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
s=s.replace("import ctypes\nimport sys\n", "import ctypes\nimport sys\nimport time\n")
old='''user32 = ctypes.windll.user32
before_hwnd = user32.GetForegroundWindow()
'''
new='''# Restore the known blank Notepad target after the diagnostic console takes focus.
# This setup click only places the caret; it does not type or alter document content.
from automation.windows.desktop import WindowsDesktop
WindowsDesktop().click(400, 400)
time.sleep(0.25)

user32 = ctypes.windll.user32
before_hwnd = user32.GetForegroundWindow()
'''
if old not in s: raise SystemExit("foreground precheck block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("SMOKE_PREPARES_NOTEPAD_FOREGROUND_WITHOUT_TYPING")
