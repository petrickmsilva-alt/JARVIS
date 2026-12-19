from pathlib import Path

p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace(
'"description": "Delegar pesquisa, leitura e navegação na web ao OpenAgent com Browser Use. Não executa ações externas irreversíveis."',
'"description": "Delegar pesquisa e navegação web ao OpenAgent com Browser Use. Sempre exige confirmação explícita antes de abrir o navegador e executar a tarefa."'
)
old='''            if name == "agent_computer_task" and not confirmed:
                raise ApprovalRequired(
                    "Confirme o controle visual do Windows pelo UI-TARS. "
                    "O agente poderá observar a tela e usar mouse/teclado; não poderá executar operações financeiras, envios ou exclusões."
                )
            self.browser.start()
            return self.open_agent.run_task(task, computer=(name == "agent_computer_task"))
'''
new='''            if not confirmed:
                if name == "agent_computer_task":
                    message = (
                        "Confirme o controle visual do Windows pelo UI-TARS. "
                        "O agente poderá observar a tela e usar mouse/teclado; "
                        "não poderá executar operações financeiras, envios ou exclusões."
                    )
                else:
                    message = (
                        "Confirme a delegação da pesquisa/navegação web ao OpenAgent + Browser Use. "
                        "O agente poderá abrir páginas, ler conteúdo e interagir com links; "
                        "não poderá autenticar, enviar formulários, concluir transações ou excluir dados."
                    )
                raise ApprovalRequired(message)
            self.browser.start()
            return self.open_agent.run_task(
                task,
                computer=(name == "agent_computer_task"),
                approved=True,
            )
'''
if old not in s: raise SystemExit("AgentRuntime delegation gate not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
s=s.replace(
'''    def run_task(self, task: str, *, computer: bool = False) -> str:
        if not self.available():
''',
'''    def run_task(self, task: str, *, computer: bool = False, approved: bool = False) -> str:
        if not approved:
            raise PermissionError("A delegação do subagente exige confirmação explícita no JARVIS.")
        if not self.available():
'''
)
s=s.replace(
'''            if computer:
                # The JARVIS approval gate has already received explicit confirmation.
                command.append("-y")
''',
'''            # JARVIS has already obtained explicit confirmation for this exact task.
            command.append("-y")
'''
)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-browser\src\browser-use.ts")
s=p.read_text(encoding="utf-8")
s=s.replace(
'''const PERMISSION_OVERRIDES: Record<string, PermissionLevel> = {
  retry_with_browser_use_agent: 'ask',
''',
'''const PERMISSION_OVERRIDES: Record<string, PermissionLevel> = {
  // browser_exec can run multi-step browser code; require the host's explicit
  // task approval before the headless JARVIS bridge may authorize it.
  browser_exec: 'ask',
  browser_login: 'ask',
  browser_feedback: 'ask',
  retry_with_browser_use_agent: 'ask',
'''
)
p.write_text(s,encoding="utf-8")
print("APPLIED_EXPLICIT_APPROVAL_TO_BOTH_SUBAGENTS")
