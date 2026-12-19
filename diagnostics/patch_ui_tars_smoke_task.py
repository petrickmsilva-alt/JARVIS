from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
start=s.index("TASK = (")
end=s.index("\n\nsettings =", start)
new='''TASK = (
    "Use exclusivamente UI-TARS para controlar visualmente a janela do Bloco de Notas "
    "que já está em primeiro plano. Observe a captura de tela. Clique uma única vez "
    "no menu 'Editar' da barra superior e, em seguida, pressione Escape para fechar "
    "o menu sem selecionar nenhuma opção. Não digite texto. Não abra arquivos, não "
    "salve, não feche janelas, não exclua, não altere configurações e não interaja "
    "com qualquer outro aplicativo. Ao final, informe que o menu foi aberto e fechado "
    "e descreva apenas o título da janela e o estado visual geral do Bloco de Notas."
)'''
s=s[:start]+new+s[end:]
old='''print("UI_TARS_TEST_TASK: FOCUS_EXISTING_NOTEPAD_AND_VISUALLY_INSPECT")
'''
new='''user32 = ctypes.windll.user32
before_hwnd = user32.GetForegroundWindow()
before_title_buffer = ctypes.create_unicode_buffer(512)
user32.GetWindowTextW(before_hwnd, before_title_buffer, len(before_title_buffer))
before_title = before_title_buffer.value
if "Bloco de Notas" not in before_title and "Notepad" not in before_title:
    raise SystemExit("UI_TARS_PRECHECK_FAILED: Notepad is not the foreground window.")
print("UI_TARS_TEST_TASK: CLICK_EDIT_MENU_AND_ESCAPE")
print("UI_TARS_PRECHECK_FOREGROUND: " + before_title)
'''
if old not in s: raise SystemExit("smoke task marker not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_TASK_SIMPLIFIED_TO_ONE_SAFE_MENU_INTERACTION")
