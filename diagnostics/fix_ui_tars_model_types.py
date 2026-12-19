from pathlib import Path
p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\ui-tars-adapter.ts")
s=p.read_text(encoding="utf-8")
old='''          class OpenAICompatibleUITarsModel extends (UITarsModel as any) {
            protected async invokeModelProvider(
'''
new='''          const BaseUITarsModel = UITarsModel as unknown as new (
            config: UiTarsModelConfig,
          ) => any
          class OpenAICompatibleUITarsModel extends BaseUITarsModel {
            constructor(config: UiTarsModelConfig) {
              super(config)
            }

            protected async invokeModelProvider(
'''
if old not in s: raise SystemExit("UI-TARS subclass declaration not found")
s=s.replace(old,new,1)
s=s.replace(
"model: new OpenAICompatibleUITarsModel(options.model),",
"model: new OpenAICompatibleUITarsModel(options.model) as any,"
)
p.write_text(s,encoding="utf-8")
print("UI_TARS_MODEL_SUBCLASS_TYPES_FIXED")
