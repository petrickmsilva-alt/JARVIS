from pathlib import Path

p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\computer-use-tool.ts")
s=p.read_text(encoding="utf-8")
old='''export function computerUseTaskTool(factory: GuiAgentFactory): ToolDefinition<{ task: string }> {
  return {
'''
new='''export function computerUseTaskTool(factory: GuiAgentFactory): ToolDefinition<{ task: string }> {
  // One visual-control attempt per CLI run. A failed action must be reported,
  // not retried automatically against the live desktop.
  let attempted = false
  return {
'''
if old not in s: raise SystemExit("computer-use factory declaration not found")
s=s.replace(old,new,1)
old='''    async execute(args, context) {
      const transcript: string[] = []
'''
new='''    async execute(args, context) {
      if (attempted) {
        return {
          ok: false,
          content: '',
          error: 'UI-TARS already made one attempt in this task. Automatic retries are disabled for safety.',
        }
      }
      attempted = true
      const transcript: string[] = []
'''
if old not in s: raise SystemExit("computer-use execute start not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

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
if old not in s: raise SystemExit("OpenAgent stderr handling point not found")
s=s.replace(old,new,1)
old='''                "ou exclusões. "
'''
new='''                "ou exclusões. Se UI-TARS retornar erro, não repita a ferramenta; informe a falha observada. "
'''
if old not in s: raise SystemExit("UI-TARS prompt safety text not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_RETRIES_DISABLED_AND_PROVIDER_DIAGNOSTICS_LOGGED")
