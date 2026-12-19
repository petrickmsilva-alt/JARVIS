from pathlib import Path
p=Path(r"C:\JARVIS\voice\gui_worker.py")
s=p.read_text(encoding="utf-8")
s=s.replace("from PySide6.QtCore import QThread, Signal\n", "from PySide6.QtCore import QThread, Signal\n\nfrom automation.agent_runtime import AgentRuntime\n")
s=s.replace("        self.engine: AIEngine | None = None\n", "        self.engine: AIEngine | None = None\n        self.agent_runtime = AgentRuntime()\n",1)
needle='''        if not text:
            return "Não consegui entender o que o senhor disse."

        if normalized in {"sair", "encerrar voz", "parar escuta"}:
'''
replacement='''        if not text:
            return "Não consegui entender o que o senhor disse."

        confirmations = {"confirmo", "confirmar", "sim autorizo", "pode executar", "autorizo"}
        cancellations = {"cancela", "cancelar", "não autorizo", "nao autorizo"}
        if self.agent_runtime.pending_action:
            if normalized in confirmations:
                try:
                    answer = "Autorização confirmada. " + self.agent_runtime.confirm_pending()
                except Exception as exc:
                    answer = f"Não foi possível concluir a ação ({type(exc).__name__})."
                return self._finish_command(text, answer)
            if normalized in cancellations:
                return self._finish_command(text, self.agent_runtime.cancel_pending())
            self.agent_runtime.cancel_pending()
        elif normalized in confirmations:
            return self._finish_command(text, "Não há nenhuma ação aguardando confirmação.")
        elif normalized in cancellations:
            return self._finish_command(text, "Não há nenhuma ação pendente para cancelar.")

        if normalized in {"sair", "encerrar voz", "parar escuta"}:
'''
if needle not in s:
    raise SystemExit("VOICE_INSERT_POINT_NOT_FOUND")
s=s.replace(needle,replacement,1)
s=s.replace('''                self.state_changed.emit("CONSULTANDO OPENAI")
                started = time.perf_counter()
                context_snapshot = list(self.history)
                answer = (
                    self.engine.ask(text, conversation_history=context_snapshot)
                    if self.engine else None
                )
''','''                self.state_changed.emit("PLANEJANDO E EXECUTANDO")
                started = time.perf_counter()
                context_snapshot = list(self.history)
                answer = (
                    self.engine.act(
                        text,
                        conversation_history=context_snapshot,
                        runtime=self.agent_runtime,
                    )
                    if self.engine else None
                )
''',1)
s=s.replace('''                if answer:
                    self.state_changed.emit(f"IA RESPONDEU EM {elapsed:.1f}s")
''','''                if answer:
                    if self.agent_runtime.pending_action:
                        self.state_changed.emit("AGUARDANDO CONFIRMAÇÃO DO DIRETOR")
                    else:
                        self.state_changed.emit(f"TAREFA CONCLUÍDA EM {elapsed:.1f}s")
''',1)
old='''        self.history.extend([
            {"role": "user", "content": text},
            {"role": "assistant", "content": answer},
        ])
        self.interaction.emit(text, answer)
        return answer

    def run(self) -> None:
'''
new='''        return self._finish_command(text, answer)

    def _finish_command(self, text: str, answer: str) -> str:
        self.history.extend([
            {"role": "user", "content": text},
            {"role": "assistant", "content": answer},
        ])
        self.interaction.emit(text, answer)
        return answer

    def run(self) -> None:
'''
if old not in s:
    raise SystemExit("VOICE_FINISH_POINT_NOT_FOUND")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("VOICE_AGENT_INTEGRATION_OK")
