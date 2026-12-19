from pathlib import Path
p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''            stderr = redact_sensitive_text(completed.stderr or "").strip()
            if completed.returncode != 0:
'''
new='''            stderr = redact_sensitive_text(completed.stderr or "").strip()
            if computer and stderr:
                self.logger.warning(
                    "UI-TARS subprocess diagnostics (redacted): %s",
                    stderr[-4000:],
                )
            if completed.returncode != 0:
'''
if old not in s: raise SystemExit("stderr diagnostic insertion point not found")
s=s.replace(old,new,1)
old='''                    "Use UI-TARS apenas para as interações necessárias à tarefa; não execute "
                    "operações financeiras, autenticação, envio ou exclusão. "
'''
new='''                    "Use UI-TARS apenas para as interações necessárias à tarefa; não execute "
                    "operações financeiras, autenticação, envio ou exclusão. Se UI-TARS retornar "
                    "erro, não repita a ferramenta; informe a falha observada. "
'''
if old not in s: raise SystemExit("UI-TARS task prompt not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("OPENAGENT_BRIDGE_LOGS_REDACTED_UI_TARS_STDERR_AND_DISALLOWS_RETRY")
