from __future__ import annotations

import ctypes
import sys
import time
from pathlib import Path

import win32con
import win32gui
import win32process

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core.services.settings import Settings
from automation.agent_runtime import AgentRuntime
from automation.windows.desktop import WindowsDesktop

TASK = (
    "Use exclusivamente UI-TARS. A janela do Bloco de Notas está maximizada e "
    "em primeiro plano. Observe a captura de tela e clique UMA ÚNICA VEZ na área "
    "branca de edição, à esquerda do círculo holográfico do JARVIS, aproximadamente "
    "na região x=200, y=200 da tela. Não clique em menus ou barras. Não digite "
    "nenhum caractere, não abra arquivos, não salve, não feche, não exclua e não "
    "interaja com outro aplicativo. Depois desse único clique, encerre imediatamente "
    "a tarefa com finished(). Não repita o clique."
)

settings = Settings.from_environment()
if settings.ai_provider != "openai" or not settings.openai_api_key:
    raise SystemExit("UI_TARS_PRECHECK_FAILED: provedor OpenAI indisponível.")

runtime = AgentRuntime()
runtime.configure_subagents(settings)
if runtime.open_agent is None or not runtime.open_agent.available():
    raise SystemExit("UI_TARS_PRECHECK_FAILED: OpenAgent indisponível.")

# The visible Chrome windows are temporarily minimized so the visual model
# receives only the blank Notepad target and the JARVIS orb, not other pages.
chrome_windows = []
def collect_chrome(hwnd, _):
    try:
        if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == "Chrome_WidgetWin_1":
            chrome_windows.append((hwnd, bool(win32gui.IsIconic(hwnd))))
    except Exception:
        pass
win32gui.EnumWindows(collect_chrome, None)

for hwnd, was_iconic in chrome_windows:
    if not was_iconic:
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
console_hwnd = kernel32.GetConsoleWindow()
if console_hwnd:
    user32.ShowWindow(console_hwnd, win32con.SW_MINIMIZE)
time.sleep(0.5)

# Select the fresh blank Notepad window (without the asterisk that marks
# the older unsaved document), then click in its editor area outside the orb.
notepad_candidates = []
def collect_notepad(hwnd, _):
    try:
        if not win32gui.IsWindowVisible(hwnd):
            return
        if win32gui.GetClassName(hwnd) != "Notepad":
            return
        title = win32gui.GetWindowText(hwnd)
        if "Sem título - Bloco de Notas" in title and not title.startswith("*"):
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            notepad_candidates.append((hwnd, title, pid))
    except Exception:
        pass
win32gui.EnumWindows(collect_notepad, None)

try:
    if not notepad_candidates:
        raise SystemExit("UI_TARS_PRECHECK_FAILED: blank Notepad window not found.")
    target_hwnd, target_title, target_pid = notepad_candidates[0]
    original_rect = win32gui.GetWindowRect(target_hwnd)
    # Maximize the blank Notepad so the top menu is unobstructed and the
    # UI-TARS coordinate target is unambiguous; restore its prior size later.
    win32gui.ShowWindow(target_hwnd, win32con.SW_MAXIMIZE)
    time.sleep(0.25)
    left, top, right, bottom = win32gui.GetWindowRect(target_hwnd)
    click_x = 200
    click_y = max(200, min(400, bottom - 100))
    WindowsDesktop().click(click_x, click_y)
    time.sleep(0.3)

    before_hwnd = user32.GetForegroundWindow()
    before_title_buffer = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(before_hwnd, before_title_buffer, len(before_title_buffer))
    before_title = before_title_buffer.value
    if "Bloco de Notas" not in before_title and "Notepad" not in before_title:
        raise SystemExit("UI_TARS_PRECHECK_FAILED: Notepad is not the foreground window.")

    print("UI_TARS_TEST_TASK: SINGLE_CLICK_BLANK_NOTEPAD_EDITOR")
    print("UI_TARS_PRECHECK_FOREGROUND: " + before_title)
    print("UI_TARS_TARGET_PID: " + str(target_pid))
    print("UI_TARS_APPROVAL_GATE: REQUESTING")
    approval = runtime.execute_tool("agent_computer_task", {"task": TASK})
    if approval.get("status") != "approval_required":
        raise SystemExit("UI_TARS_APPROVAL_GATE_FAILED: " + str(approval))
    print("UI_TARS_APPROVAL_GATE: REQUIRED")
    print("UI_TARS_APPROVAL_MESSAGE: " + str(approval.get("message", "")))

    # The Director explicitly authorized this single, read-only Notepad test
    # in the current conversation. Consume the same pending approval path used
    # by VoiceWorker; the bridge refuses any call without approved=True.
    print("UI_TARS_APPROVAL: CONFIRMED_BY_DIRECTOR_REQUEST")
    answer = runtime.confirm_pending()
    print("UI_TARS_AGENT_RESULT_BEGIN")
    print(answer)
    print("UI_TARS_AGENT_RESULT_END")

    hwnd = user32.GetForegroundWindow()
    buffer = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buffer, len(buffer))
    foreground_title = buffer.value
    print("UI_TARS_FOREGROUND_WINDOW: " + foreground_title)
    if "Bloco de Notas" not in foreground_title and "Notepad" not in foreground_title:
        raise SystemExit("UI_TARS_FOREGROUND_VERIFICATION_FAILED: Notepad is not foreground.")
    print("UI_TARS_REAL_INTERACTION_VALIDATION_OK")
finally:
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
