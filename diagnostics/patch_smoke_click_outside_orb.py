from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
s=s.replace("WindowsDesktop().click(400, 400)", "WindowsDesktop().click(200, 400)")
p.write_text(s,encoding="utf-8")
print("FOCUS_POINT_MOVED_OUTSIDE_ORB_OVERLAY")
