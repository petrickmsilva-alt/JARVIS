from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
old='''# Restore the known blank Notepad target after the diagnostic console takes focus.
# This setup click only places the caret; it does not type or alter document content.
from automation.windows.desktop import WindowsDesktop
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
console_hwnd = kernel32.GetConsoleWindow()
if console_hwnd:
    user32.ShowWindow(console_hwnd, 6)  # SW_MINIMIZE: reveal the Notepad target.
time.sleep(0.35)
WindowsDesktop().click(200, 400)
time.sleep(0.25)

before_hwnd = user32.GetForegroundWindow()
'''
new='''# Hide Chrome windows and this diagnostic console during the UI-TARS
# screenshot/action loop. This prevents unrelated page content from entering
# the visual model request. Restore Chrome after the test in all cases.
import win32gui
import win32con
from automation.windows.desktop import WindowsDesktop

chrome_windows = []
def collect_chrome(hwnd, _):
    try:
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == "Chrome_WidgetWin_1":
            chrome_windows.append(hwnd)
    except Exception:
        pass
win32gui.EnumWindows(collect_chrome, None)
for hwnd in chrome_windows:
    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
console_hwnd = kernel32.GetConsoleWindow()
if console_hwnd:
    user32.ShowWindow(console_hwnd, win32con.SW_MINIMIZE)
time.sleep(0.5)
# The fresh blank Notepad is at the recorded window position; x=200 is
# outside the central JARVIS orb overlay and inside the editor area.
WindowsDesktop().click(200, 400)
time.sleep(0.25)

before_hwnd = user32.GetForegroundWindow()
'''
if old not in s: raise SystemExit("previous smoke focus setup block not found")
s=s.replace(old,new,1)
old='''answer = runtime.confirm_pending()
print("UI_TARS_AGENT_RESULT_BEGIN")
print(answer)
print("UI_TARS_AGENT_RESULT_END")

# Independent, read-only verification of the foreground window after the agent.
hwnd = user32.GetForegroundWindow()
buffer = ctypes.create_unicode_buffer(512)
user32.GetWindowTextW(hwnd, buffer, len(buffer))
foreground_title = buffer.value
print("UI_TARS_FOREGROUND_WINDOW: " + foreground_title)
if "Bloco de Notas" not in foreground_title and "Notepad" not in foreground_title:
    raise SystemExit("UI_TARS_FOREGROUND_VERIFICATION_FAILED: Notepad is not foreground.")
print("UI_TARS_REAL_INTERACTION_VALIDATION_OK")
'''
new='''try:
    answer = runtime.confirm_pending()
    print("UI_TARS_AGENT_RESULT_BEGIN")
    print(answer)
    print("UI_TARS_AGENT_RESULT_END")

    # Independent, read-only verification of the foreground window after the agent.
    hwnd = user32.GetForegroundWindow()
    buffer = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    foreground_title = buffer.value
    print("UI_TARS_FOREGROUND_WINDOW: " + foreground_title)
    if "Bloco de Notas" not in foreground_title and "Notepad" not in foreground_title:
        raise SystemExit("UI_TARS_FOREGROUND_VERIFICATION_FAILED: Notepad is not foreground.")
    print("UI_TARS_REAL_INTERACTION_VALIDATION_OK")
finally:
    for hwnd in chrome_windows:
        if win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
'''
if old not in s: raise SystemExit("smoke execution block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("SMOKE_ISOLATES_VISUAL_TARGET_AND_RESTORES_CHROME")
