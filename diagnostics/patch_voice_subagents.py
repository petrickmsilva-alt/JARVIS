from pathlib import Path
p=Path(r"C:\JARVIS\voice\gui_worker.py")
s=p.read_text(encoding="utf-8")
old='''            self.engine = AIEngine(settings, self.logger)
            self.logger.info(
'''
new='''            self.engine = AIEngine(settings, self.logger)
            self.agent_runtime.configure_subagents(settings, self.logger)
            self.logger.info(
'''
if old not in s: raise SystemExit("VoiceWorker initialization point not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8").replace(
"                command.insert(-0 if False else len(command), \"-y\")",
"                command.append(\"-y\")"
)
p.write_text(s,encoding="utf-8")
print("PATCHED_VOICE_SUBAGENT_BOOTSTRAP_AND_COMMAND")
