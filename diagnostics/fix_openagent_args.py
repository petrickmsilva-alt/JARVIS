from pathlib import Path
p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''            command = [self.node, str(self.cli), str(self.entry), "-p", prompt]
            if computer:
                # The JARVIS approval gate has already received explicit confirmation.
                command.append("-y")
'''
new='''            command = [self.node, str(self.cli), str(self.entry)]
            if computer:
                # The JARVIS approval gate has already received explicit confirmation.
                command.append("-y")
            command.extend(["-p", prompt])
'''
if old not in s: raise SystemExit("OpenAgent CLI argument block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("FIXED_OPENAGENT_CLI_ARGUMENT_ORDER")
