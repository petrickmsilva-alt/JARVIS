from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
old='''    target_hwnd, target_title, target_pid = notepad_candidates[0]
    left, top, right, bottom = win32gui.GetWindowRect(target_hwnd)
    orb_left = 370
    click_x = left + 100 if left + 100 < orb_left else right - 100
    click_y = top + min(250, max(100, (bottom - top) // 2))
    WindowsDesktop().click(click_x, click_y)
'''
new='''    target_hwnd, target_title, target_pid = notepad_candidates[0]
    original_rect = win32gui.GetWindowRect(target_hwnd)
    # Maximize the blank Notepad so the top menu is unobstructed and the
    # UI-TARS coordinate target is unambiguous; restore its prior size later.
    win32gui.ShowWindow(target_hwnd, win32con.SW_MAXIMIZE)
    time.sleep(0.25)
    left, top, right, bottom = win32gui.GetWindowRect(target_hwnd)
    click_x = 200
    click_y = max(200, min(400, bottom - 100))
    WindowsDesktop().click(click_x, click_y)
'''
if old not in s: raise SystemExit("Notepad target setup block not found")
s=s.replace(old,new,1)
old='''finally:
    for hwnd, was_iconic in chrome_windows:
        if not was_iconic and win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
'''
new='''finally:
    if "target_hwnd" in locals() and win32gui.IsWindow(target_hwnd):
        win32gui.ShowWindow(target_hwnd, win32con.SW_RESTORE)
        if "original_rect" in locals():
            left, top, right, bottom = original_rect
            win32gui.SetWindowPos(
                target_hwnd, None, left, top, right - left, bottom - top,
                win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE,
            )
    for hwnd, was_iconic in chrome_windows:
        if not was_iconic and win32gui.IsWindow(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
'''
if old not in s: raise SystemExit("smoke finally block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("NOTEPAD_MAXIMIZE_AND_RESTORE_ADDED_TO_SMOKE")
