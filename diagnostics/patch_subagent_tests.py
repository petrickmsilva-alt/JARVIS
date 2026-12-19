from pathlib import Path
p=Path(r"C:\JARVIS\tests\unit\test_agent_tools.py")
s=p.read_text(encoding="utf-8")
old='''        result = self.runtime.execute_tool(
            "agent_web_task", {"task": "Pesquise documentação oficial do Python."}
        )
        self.assertEqual(result["status"], "ok")
        self.runtime.open_agent.run_task.assert_called_once_with(
            "Pesquise documentação oficial do Python.", computer=False
        )
        self.runtime.browser.start.assert_called_once_with()
'''
new='''        result = self.runtime.execute_tool(
            "agent_web_task", {"task": "Pesquise documentação oficial do Python."}
        )
        self.assertEqual(result["status"], "approval_required")
        self.runtime.open_agent.run_task.assert_not_called()
        self.runtime.confirm_pending()
        self.runtime.open_agent.run_task.assert_called_once_with(
            "Pesquise documentação oficial do Python.", computer=False, approved=True
        )
        self.runtime.browser.start.assert_called_once_with()
'''
if old not in s: raise SystemExit("web subagent test block not found")
s=s.replace(old,new,1)
s=s.replace(
'''            "Abra o Bloco de Notas.", computer=True
''',
'''            "Abra o Bloco de Notas.", computer=True, approved=True
''',
1
)
s=s.replace(
'''from automation.agent_runtime import AgentRuntime
''',
'''from automation.agent_runtime import AgentRuntime
from automation.open_agent_bridge import OpenAgentBridge
''',
1
)
append='''

    def test_open_agent_bridge_refuses_unapproved_delegation(self):
        bridge = OpenAgentBridge(api_key="not-a-real-key", model="test-model")
        with self.assertRaises(PermissionError):
            bridge.run_task("Do not execute", computer=False)
'''
s=s.rstrip()+append+"\\n"
p.write_text(s,encoding="utf-8")
print("UPDATED_SUBAGENT_APPROVAL_TESTS")
