from pathlib import Path
p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
s=s.replace(
"from automation.policy import ApprovalRequired\n",
"from automation.policy import ApprovalRequired\nfrom automation.open_agent_bridge import OpenAgentBridge\n",
1)
needle='''        {"type": "function", "function": {"name": "open_application",'''
insert='''        {"type": "function", "function": {"name": "agent_web_task", "description": "Delegar pesquisa, leitura e navegação na web ao OpenAgent com Browser Use. Não executa ações externas irreversíveis.", "parameters": {"type": "object", "properties": {"task": {"type": "string", "minLength": 1, "maxLength": 4000}}, "required": ["task"], "additionalProperties": False}}},
        {"type": "function", "function": {"name": "agent_computer_task", "description": "Delegar uma tarefa de controle visual do Windows ao OpenAgent com UI-TARS. Sempre exige confirmação explícita do Diretor antes de controlar mouse e teclado.", "parameters": {"type": "object", "properties": {"task": {"type": "string", "minLength": 1, "maxLength": 4000}}, "required": ["task"], "additionalProperties": False}}},
'''
if needle not in s: raise SystemExit("tool definitions insertion point not found")
s=s.replace(needle,insert+needle,1)
s=s.replace(
"        self.pending_action: tuple[str, dict[str, Any]] | None = None\n",
"        self.pending_action: tuple[str, dict[str, Any]] | None = None\n        self.open_agent: OpenAgentBridge | None = None\n",
1)
needle2="    def tool_definitions(self) -> list[dict[str, Any]]:\n"
method='''    def configure_subagents(self, settings: Any, logger: Any = None) -> None:
        """Configura os subagentes com a credencial já carregada pelo JARVIS."""
        if getattr(settings, "ai_provider", "") == "openai" and getattr(settings, "openai_api_key", ""):
            self.open_agent = OpenAgentBridge(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                logger=logger,
            )
        else:
            self.open_agent = None

'''
if needle2 not in s: raise SystemExit("method insertion point not found")
s=s.replace(needle2,method+needle2,1)
needle3='''    def _dispatch(self, name: str, args: dict[str, Any], confirmed: bool = False) -> Any:
        if name == "open_application":
'''
replace3='''    def _dispatch(self, name: str, args: dict[str, Any], confirmed: bool = False) -> Any:
        if name in {"agent_web_task", "agent_computer_task"}:
            if self.open_agent is None or not self.open_agent.available():
                raise RuntimeError("OpenAgent não está disponível; verifique a instalação e o provedor configurado.")
            task = str(args.get("task", "")).strip()
            if not task or len(task) > 4000:
                raise ValueError("A tarefa do subagente é inválida ou excede 4.000 caracteres.")
            if name == "agent_computer_task" and not confirmed:
                raise ApprovalRequired(
                    "Confirme o controle visual do Windows pelo UI-TARS. "
                    "O agente poderá observar a tela e usar mouse/teclado; não poderá executar operações financeiras, envios ou exclusões."
                )
            self.browser.start()
            return self.open_agent.run_task(task, computer=(name == "agent_computer_task"))

        if name == "open_application":
'''
if needle3 not in s: raise SystemExit("dispatch insertion point not found")
s=s.replace(needle3,replace3,1)
p.write_text(s,encoding="utf-8")
print("PATCHED_AGENT_RUNTIME")
