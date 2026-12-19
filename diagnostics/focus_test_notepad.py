import ctypes, time, sys
import win32gui, win32con, win32process, win32api
target_pid = 7200
target = None
def collect(hwnd, _):
    global target
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid == target_pid and win32gui.IsWindowVisible(hwnd):
            target = hwnd
    except Exception:
        pass
win32gui.EnumWindows(collect, None)
if not target:
    raise SystemExit("NOTEPAD_WINDOW_NOT_FOUND")
user32 = ctypes.windll.user32
current_thread = win32api.GetCurrentThreadId()
target_thread, _ = win32process.GetWindowThreadProcessId(target)
user32.AllowSetForegroundWindow(-1)
user32.AttachThreadInput(current_thread, target_thread, True)
try:
    win32gui.ShowWindow(target, win32con.SW_RESTORE)
    win32gui.BringWindowToTop(target)
    user32.SetForegroundWindow(target)
    user32.SetFocus(target)
finally:
    user32.AttachThreadInput(current_thread, target_thread, False)
time.sleep(0.4)
active = win32gui.GetForegroundWindow()
print("TARGET_TITLE", win32gui.GetWindowText(target))
print("ACTIVE_TITLE", win32gui.GetWindowText(active))
print("ACTIVE_MATCH", active == target)
if active != target:
    raise SystemExit("NOTEPAD_FOCUS_FAILED")
print("NOTEPAD_FOCUS_OK")
