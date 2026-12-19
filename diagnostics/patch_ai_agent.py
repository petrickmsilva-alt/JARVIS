from pathlib import Path
p=Path(r"C:\JARVIS\ai\engine.py")
s=p.read_text(encoding="utf-8")
marker="    def transcribe_audio(self, wav_audio: bytes) -> str | None:\n"
insert='''    def act(self, prompt: str, conversation_history=None, runtime=None) -> str | None:
        """Executa raciocínio com ferramentas locais quando o provedor oferece tool calling."""
        if not self.provider:
            return None
        method = getattr(self.provider, "generate_with_tools", None)
        if not callable(method) or runtime is None:
            return self.ask(prompt, conversation_history=conversation_history)
        try:
            return method(
                prompt,
                system_prompt=self.settings.ai_system_prompt,
                conversation_history=conversation_history,
                tools=runtime.tool_definitions(),
                tool_executor=runtime.execute_tool,
            )
        except Exception as exc:
            self.logger.warning("Falha no agente com ferramentas (%s).", type(exc).__name__)
            return None

'''
if marker not in s:
    raise SystemExit("AI_ENGINE_INSERT_POINT_NOT_FOUND")
s=s.replace(marker,insert+marker,1)
p.write_text(s,encoding="utf-8")
print("AI_ENGINE_AGENT_OK")
