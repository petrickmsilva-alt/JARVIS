from __future__ import annotations
import subprocess, time, sys
import win32gui, win32con, win32process

before = set()
def collect_before(hwnd, _):
    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if win32gui.IsWindowVisible(hwnd):
            before.add(pid)
    except Exception:
        pass
win32gui.EnumWindows(collect_before, None)

proc = subprocess.Popen(["notepad.exe"], close_fds=True)
deadline = time.time() + 8
target = None
while time.time() < deadline:
    found = []
    def collect(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            title = win32gui.GetWindowText(hwnd).strip()
            if pid == proc.pid and title:
                found.append((hwnd, title, pid))
        except Exception:
            pass
    win32gui.EnumWindows(collect, None)
    if found:
        target = found[0]
        break
    time.sleep(0.25)

if not target:
    raise SystemExit("PREPARE_NOTEPAD_FAILED: new visible Notepad window not found")

hwnd, title, pid = target
win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
win32gui.SetForegroundWindow(hwnd)
time.sleep(0.3)
active = win32gui.GetForegroundWindow()
active_title = win32gui.GetWindowText(active)
print("NEW_NOTEPAD_PID", pid)
print("NEW_NOTEPAD_TITLE", title)
print("FOREGROUND_TITLE", active_title)
if active != hwnd:
    raise SystemExit("PREPARE_NOTEPAD_FAILED: new Notepad is not foreground")
if "Bloco de Notas" not in active_title and "Notepad" not in active_title:
    raise SystemExit("PREPARE_NOTEPAD_FAILED: foreground is not Notepad")
print("PREPARE_NOTEPAD_OK")
