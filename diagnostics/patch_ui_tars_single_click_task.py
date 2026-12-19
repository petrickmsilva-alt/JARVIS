from pathlib import Path

p=Path(r"C:\JARVIS\agents\open-agent\apps\cli\src\runtime.ts")
s=p.read_text(encoding="utf-8")
if "maxLoopCount: 3" not in s: raise SystemExit("UI-TARS loop limit 3 not found")
s=s.replace("maxLoopCount: 3", "maxLoopCount: 2", 1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\diagnostics\smoke_ui_tars_notepad.py")
s=p.read_text(encoding="utf-8")
start=s.index("TASK = (")
end=s.index("\n\nsettings =", start)
new='''TASK = (
    "Use exclusivamente UI-TARS. A janela do Bloco de Notas está maximizada e "
    "em primeiro plano. Observe a captura de tela e clique UMA ÚNICA VEZ na área "
    "branca de edição, à esquerda do círculo holográfico do JARVIS, aproximadamente "
    "na região x=200, y=200 da tela. Não clique em menus ou barras. Não digite "
    "nenhum caractere, não abra arquivos, não salve, não feche, não exclua e não "
    "interaja com outro aplicativo. Depois desse único clique, encerre imediatamente "
    "a tarefa com finished(). Não repita o clique."
)'''
s=s[:start]+new+s[end:]
s=s.replace("UI_TARS_TEST_TASK: CLICK_EDIT_MENU_AND_ESCAPE", "UI_TARS_TEST_TASK: SINGLE_CLICK_BLANK_NOTEPAD_EDITOR")
p.write_text(s,encoding="utf-8")
print("UI_TARS_SMOKE_REDUCED_TO_ONE_MOUSE_CLICK_AND_TWO_LOOPS")
