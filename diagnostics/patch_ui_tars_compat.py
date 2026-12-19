from pathlib import Path
p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\ui-tars-adapter.ts")
s=p.read_text(encoding="utf-8")
s=s.replace("@ts-expect-error optional peer dependency", "@ts-ignore optional peer dependency")
old='''              onData: ({ data }: { data: GuiAgentUpdate }) => {
                onUpdate(data)
                if (data.status === 'end' || data.status === 'max_loop') resolve()
              },
'''
new='''              onData: ({ data }: { data: any }) => {
                // UI-TARS 1.2.x added pause/call_user/error/user_stopped states;
                // normalize them to the deliberately smaller adapter contract.
                const rawStatus = String(data.status ?? 'running')
                const status: GuiAgentUpdate['status'] =
                  rawStatus === 'end' ? 'end'
                  : rawStatus === 'max_loop' || rawStatus === 'error'
                    || rawStatus === 'call_user' || rawStatus === 'user_stopped'
                    ? 'max_loop'
                    : rawStatus === 'init' ? 'init' : 'running'
                const conversations = Array.isArray(data.conversations)
                  ? data.conversations.map((item: any) => ({
                      from: item.from === 'gpt' ? 'gpt' as const
                        : item.from === 'human' ? 'human' as const
                        : 'screenshotBase64' as const,
                      value: String(item.value ?? ''),
                    }))
                  : []
                onUpdate({ status, conversations })
                if (status === 'end' || status === 'max_loop') resolve()
              },
'''
if old not in s: raise SystemExit("UI-TARS callback block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("PATCHED_UI_TARS_1_2_COMPATIBILITY")
