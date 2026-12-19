from pathlib import Path
p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\ui-tars-adapter.ts")
s=p.read_text(encoding="utf-8")
old='''                const status: GuiAgentUpdate['status'] =
                  rawStatus === 'end' ? 'end'
                  : rawStatus === 'max_loop' || rawStatus === 'error'
                    || rawStatus === 'call_user' || rawStatus === 'user_stopped'
                    ? 'max_loop'
                    : rawStatus === 'init' ? 'init' : 'running'
'''
new='''                // Do not resolve the task promise on SDK error: GUIAgent
                // invokes onError immediately after its final onData update.
                // Resolving here would swallow the actual provider error.
                const status: GuiAgentUpdate['status'] =
                  rawStatus === 'end' ? 'end'
                  : rawStatus === 'max_loop' || rawStatus === 'call_user'
                    || rawStatus === 'user_stopped'
                    ? 'max_loop'
                    : rawStatus === 'init' ? 'init' : 'running'
'''
if old not in s: raise SystemExit("UI-TARS status mapping not found")
s=s.replace(old,new,1)
old='''                if (status === 'end' || status === 'max_loop') resolve()
'''
new='''                if (status === 'end' || rawStatus === 'max_loop'
                  || rawStatus === 'call_user' || rawStatus === 'user_stopped') resolve()
'''
if old not in s: raise SystemExit("UI-TARS promise resolution not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_PROVIDER_ERRORS_WILL_PROPAGATE")
