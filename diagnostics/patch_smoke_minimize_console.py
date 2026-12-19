from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
old='''from automation.windows.desktop import WindowsDesktop
WindowsDesktop().click(400, 400)
time.sleep(0.25)

user32 = ctypes.windll.user32
'''
new='''from automation.windows.desktop import WindowsDesktop
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
console_hwnd = kernel32.GetConsoleWindow()
if console_hwnd:
    user32.ShowWindow(console_hwnd, 6)  # SW_MINIMIZE: reveal the Notepad target.
time.sleep(0.35)
WindowsDesktop().click(400, 400)
time.sleep(0.25)

'''
if old not in s: raise SystemExit("Notepad focus setup block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("SMOKE_MINIMIZES_ITS_CONSOLE_BEFORE_FOCUSING_NOTEPAD")
