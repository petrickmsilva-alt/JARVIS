from pathlib import Path

p=Path(r"C:\JARVIS\automation\agent_runtime.py")
s=p.read_text(encoding="utf-8")
old='''            self.browser.start()
            return self.open_agent.run_task(
'''
new='''            if name == "agent_web_task":
                self.browser.start()
            return self.open_agent.run_task(
'''
if old not in s: raise SystemExit("AgentRuntime browser start block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''                "BROWSER_USE": "1",
                "BROWSER_PROFILE_DIR": str(self.profile_dir),
'''
new='''                # Computer-use tasks must not also expose Browser Use tools.
                "BROWSER_USE": "0" if computer else "1",
                "BROWSER_PROFILE_DIR": str(self.profile_dir) if not computer else "",
'''
if old not in s: raise SystemExit("OpenAgent browser environment block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\agents\open-agent\apps\cli\src\runtime.ts")
s=p.read_text(encoding="utf-8")
old='''          model: {
          // Same endpoint and key as the main LLM; COMPUTER_USE_MODEL only
'''
# Match with exact indentation from source
if old not in s:
    old='''        model: {
          // Same endpoint and key as the main LLM; COMPUTER_USE_MODEL only
'''
    new='''        model: {
          // Same endpoint and key as the main LLM; COMPUTER_USE_MODEL only
'''
    # Insert maxLoopCount at factory options level instead.
    marker='''        },
      })
      tools.register(computerUseTaskTool(factory))
'''
    replacement='''        },
        // Keep this real-desktop smoke task bounded; the agent cannot loop indefinitely.
        maxLoopCount: 6,
      })
      tools.register(computerUseTaskTool(factory))
'''
    if marker not in s: raise SystemExit("UI-TARS factory options insertion point not found")
    s=s.replace(marker,replacement,1)
else:
    raise SystemExit("Unexpected indentation; refusing automatic runtime patch")
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\tests\unit\test_agent_tools.py")
s=p.read_text(encoding="utf-8")
old='''        self.runtime.open_agent.run_task.assert_called_once_with(
            "Abra o Bloco de Notas.", computer=True, approved=True
        )
'''
new='''        self.runtime.open_agent.run_task.assert_called_once_with(
            "Abra o Bloco de Notas.", computer=True, approved=True
        )
        self.runtime.browser.start.assert_not_called()
'''
if old not in s: raise SystemExit("UI-TARS test assertion insertion point not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_TEST_HARDENING_APPLIED")
