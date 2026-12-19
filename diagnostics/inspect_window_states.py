import win32gui,win32process,win32con
def collect(hwnd,_):
    try:
        if not win32gui.IsWindowVisible(hwnd): return
        cls=win32gui.GetClassName(hwnd)
        title=win32gui.GetWindowText(hwnd)
        _,pid=win32process.GetWindowThreadProcessId(hwnd)
        if cls=="Chrome_WidgetWin_1":
            label="CHROME_WINDOW"
        elif "Bloco de Notas" in title or "Notepad" in title:
            label="NOTEPAD "+title
        elif "J.A.R.V.I.S" in title:
            label="JARVIS_ORB"
        else:
            label="OTHER_WINDOW"
        rect=win32gui.GetWindowRect(hwnd)
        print(label,"PID",pid,"ICONIC",win32gui.IsIconic(hwnd),"RECT",rect)
    except Exception: pass
win32gui.EnumWindows(collect,None)
active=win32gui.GetForegroundWindow()
print("FOREGROUND_CLASS",win32gui.GetClassName(active),"ICONIC",win32gui.IsIconic(active))
