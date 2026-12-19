from pathlib import Path
p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''            env = os.environ.copy()
            env.update({
                "OPENAI_BASE_URL": env.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
'''
new='''            # Do not forward the JARVIS process environment wholesale. The
            # subagent receives only Windows runtime variables and the single
            # model credential it needs; OpenAgent's own .env is bypassed.
            inherited_names = {
                "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE",
                "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH", "COMSPEC",
                "PATHEXT", "PROGRAMFILES", "PROGRAMFILES(X86)",
                "PROCESSOR_ARCHITECTURE", "NUMBER_OF_PROCESSORS",
            }
            env = {
                key: value for key, value in os.environ.items()
                if key.upper() in inherited_names
            }
            env.update({
                "OPEN_AGENT_ENV_FILE": str(self.root / "__jarvis_empty_env__.env"),
                "OPENAI_BASE_URL": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
'''
if old not in s: raise SystemExit("environment setup block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("HARDENED_SUBAGENT_ENVIRONMENT")
