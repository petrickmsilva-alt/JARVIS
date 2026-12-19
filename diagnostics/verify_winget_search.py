from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automation.agent_runtime import AgentRuntime

runtime = AgentRuntime()
result = runtime.execute_tool("software_search", {"query": "7zip"})
print("STATUS", result.get("status"))
payload = result.get("result", {})
for package in payload.get("packages", []):
    print(package.get("name"), "|", package.get("id"), "|", package.get("version"))
if result.get("status") != "ok" or not payload.get("packages"):
    raise SystemExit(1)
