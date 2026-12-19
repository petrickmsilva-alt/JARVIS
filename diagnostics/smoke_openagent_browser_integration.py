import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
from core.services.settings import Settings
from automation.agent_runtime import AgentRuntime

runtime=AgentRuntime()
runtime.configure_subagents(Settings.from_environment())
if runtime.open_agent is None or not runtime.open_agent.available():
    raise SystemExit("OPENAGENT_NOT_AVAILABLE")
result=runtime.execute_tool(
    "agent_web_task",
    {"task": "Use a ferramenta browser_exec do Browser Use para executar este código no navegador conectado: "
     "new_tab('https://github.com/browser-use/browser-use'); wait_for_load(); print(page_info()). "
     "Retorne literalmente o título e a URL informados. Não faça login, não clique e não altere nada."},
)
if result.get("status") != "approval_required":
    raise SystemExit("AGENT_RUNTIME_APPROVAL_GATE_FAILED: " + str(result))
# Benign smoke test: simulate the Director's explicit approval for this
# single read-only navigation to the public Browser Use GitHub repository.
answer=runtime.confirm_pending()
print("AGENT_RUNTIME_OPENAGENT_BROWSER_USE_LIVE_RESULT")
print(answer)
if "github.com/browser-use/browser-use" not in answer.lower() or "github -" not in answer.lower():
    raise SystemExit("AGENT_RUNTIME_BROWSER_VALIDATION_FAILED")
print("AGENT_RUNTIME_BROWSER_VALIDATION_OK")
