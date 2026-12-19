import win32gui,win32process
def cb(hwnd,_):
    try:
        if not win32gui.IsWindowVisible(hwnd): return
        cls=win32gui.GetClassName(hwnd)
        _,pid=win32process.GetWindowThreadProcessId(hwnd)
        title=win32gui.GetWindowText(hwnd)
        if cls=="Chrome_WidgetWin_1": name="CHROME"
        elif "Bloco de Notas" in title or "Notepad" in title: name="NOTEPAD"
        elif "J.A.R.V.I.S" in title: name="ORB"
        else: return
        print(name,"PID",pid,"ICONIC",bool(win32gui.IsIconic(hwnd)),"RECT",win32gui.GetWindowRect(hwnd))
    except Exception: pass
win32gui.EnumWindows(cb,None)
h=win32gui.GetForegroundWindow()
print("FOREGROUND_CLASS",win32gui.GetClassName(h),"ICONIC",bool(win32gui.IsIconic(h)))
