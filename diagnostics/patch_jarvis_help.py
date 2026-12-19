from pathlib import Path
p=Path(r"C:\JARVIS\voice\gui_worker.py")
s=p.read_text(encoding="utf-8")
old='''                "Posso conversar, responder perguntas, manter o contexto desta sessão, "
                "informar hora e data e executar os comandos locais autorizados."
'''
new='''                "Posso conversar, responder perguntas, manter o contexto desta sessão, "
                "informar hora e data, executar comandos locais autorizados e delegar pesquisas "
                "na web ao Browser Use ou tarefas visuais ao UI-TARS, sempre após sua confirmação."
'''
if old not in s: raise SystemExit("help response text not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UPDATED_JARVIS_HELP_FOR_SUBAGENTS")
