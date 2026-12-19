from pathlib import Path
p=Path(r"C:\JARVIS\diagnostics\smoke_openagent_browser_integration.py")
s=p.read_text(encoding="utf-8")
old='''if result.get("status") != "ok":
    raise SystemExit("AGENT_RUNTIME_WEB_TASK_FAILED: " + str(result))
answer=str(result.get("result",""))
'''
new='''if result.get("status") != "approval_required":
    raise SystemExit("AGENT_RUNTIME_APPROVAL_GATE_FAILED: " + str(result))
# Benign smoke test: simulate the Director's explicit approval for this
# single read-only navigation to the public Browser Use GitHub repository.
answer=runtime.confirm_pending()
'''
if old not in s: raise SystemExit("live smoke result handling not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("SMOKE_NOW_EXERCISES_APPROVAL_GATE")
