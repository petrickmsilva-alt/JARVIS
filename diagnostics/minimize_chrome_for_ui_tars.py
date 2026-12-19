import time, win32gui, win32con, win32process
targets=[]
def collect(hwnd, _):
    try:
        if not win32gui.IsWindowVisible(hwnd):
            return
        title=win32gui.GetWindowText(hwnd)
        cls=win32gui.GetClassName(hwnd)
        if cls == "Chrome_WidgetWin_1":
            targets.append((hwnd,title))
    except Exception:
        pass
win32gui.EnumWindows(collect,None)
for hwnd,title in targets:
    win32gui.ShowWindow(hwnd,win32con.SW_MINIMIZE)
time.sleep(0.5)
active=win32gui.GetForegroundWindow()
print("MINIMIZED_CHROME_WINDOWS",len(targets))
print("FOREGROUND_TITLE",win32gui.GetWindowText(active))
print("FOREGROUND_CLASS",win32gui.GetClassName(active))
