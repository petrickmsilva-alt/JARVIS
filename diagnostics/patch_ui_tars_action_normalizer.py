from pathlib import Path

p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\ui-tars-adapter.ts")
s=p.read_text(encoding="utf-8")
old='''              const content = response.choices?.[0]?.message?.content
              return {
                prediction: typeof content === 'string' ? content : '',
'''
new='''              const content = response.choices?.[0]?.message?.content
              let prediction = typeof content === 'string' ? content.trim() : ''
              // GPT-4o-mini often wraps the required Thought/Action output in
              // Markdown fences and appends inline comments. The UI-TARS
              // action-parser expects the raw function call, without either.
              const fence = String.fromCharCode(96).repeat(3)
              prediction = prediction
                .replace(new RegExp(fence + '(?:[a-zA-Z0-9_-]+)?\\\\s*', 'g'), '')
                .replace(new RegExp(fence, 'g'), '')
                .trim()
              const actionMatch = prediction.match(/^\\\\s*Action:\\\\s*(.+)$/im)
              if (actionMatch) {
                const action = actionMatch[1].split('#', 1)[0].trim()
                const thoughtMatch = prediction.match(/^\\\\s*Thought:\\\\s*(.+)$/im)
                prediction = [
                  (thoughtMatch ? 'Thought: ' + thoughtMatch[1].trim() : 'Thought: Execute the requested safe UI action.'),
                  'Action: ' + action,
                ].join('\\\\n')
              }
              return {
                prediction,
'''
if old not in s: raise SystemExit("UI-TARS prediction return block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")

p=Path(r"C:\JARVIS\automation\open_agent_bridge.py")
s=p.read_text(encoding="utf-8")
old='''                    "O Diretor confirmou previamente uma tarefa de controle visual do computador. "
                    "Use UI-TARS apenas para as interações necessárias à tarefa; não execute "
'''
new='''                    "O Diretor confirmou previamente uma tarefa de controle visual do computador. "
                    "Faça exatamente uma chamada a computer_use_task contendo a tarefa visual completa; "
                    "não divida a tarefa em várias chamadas. Use UI-TARS apenas para as interações "
                    "necessárias; não execute "
'''
if old not in s: raise SystemExit("UI-TARS single-call prompt insertion point not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_ACTION_OUTPUT_NORMALIZATION_AND_SINGLE_TOOL_CALL_APPLIED")
