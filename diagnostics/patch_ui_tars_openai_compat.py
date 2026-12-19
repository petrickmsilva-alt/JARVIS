from pathlib import Path
p=Path(r"C:\JARVIS\agents\open-agent\packages\tools-computer\src\ui-tars-adapter.ts")
s=p.read_text(encoding="utf-8")
old='''          const [{ GUIAgent }, { NutJSOperator }] = await Promise.all([
            // @ts-ignore optional peer dependency, not installed by this package
            import('@ui-tars/sdk'),
            // @ts-ignore optional peer dependency, not installed by this package
            import('@ui-tars/operator-nut-js'),
          ])

          await new Promise<void>((resolve, reject) => {
            const agent = new GUIAgent({
              model: options.model,
'''
new='''          const [
            { GUIAgent, UITarsModelVersion },
            { NutJSOperator },
            { UITarsModel },
            { default: OpenAI },
          ] = await Promise.all([
            // @ts-ignore optional peer dependency, not installed by this package
            import('@ui-tars/sdk'),
            // @ts-ignore optional peer dependency, not installed by this package
            import('@ui-tars/operator-nut-js'),
            // @ts-ignore optional peer dependency, not installed by this package
            import('@ui-tars/sdk/core'),
            import('openai'),
          ])

          // UI-TARS SDK 1.2.3 sends null-valued Chat Completions fields
          // (notably stop:null), which the official OpenAI endpoint rejects.
          // Keep its screenshot/action parser and replace only the provider
          // request with a standards-compliant OpenAI Chat Completions call.
          class OpenAICompatibleUITarsModel extends (UITarsModel as any) {
            protected async invokeModelProvider(
              _uiTarsVersion: unknown,
              params: any,
              requestOptions: { signal?: AbortSignal },
              headers?: Record<string, string>,
            ): Promise<any> {
              const startedAt = Date.now()
              const config = (this as any).modelConfig
              const client = new OpenAI({
                baseURL: config.baseURL,
                apiKey: config.apiKey,
                maxRetries: 0,
              })
              const response = await client.chat.completions.create(
                {
                  model: config.model,
                  messages: params.messages,
                  max_tokens: config.max_tokens ?? 1000,
                  temperature: config.temperature ?? 0,
                  top_p: config.top_p ?? 0.7,
                },
                {
                  signal: requestOptions?.signal,
                  timeout: 30000,
                  headers,
                },
              )
              const content = response.choices?.[0]?.message?.content
              return {
                prediction: typeof content === 'string' ? content : '',
                costTime: Date.now() - startedAt,
                costTokens: response.usage?.total_tokens ?? 0,
              }
            }
          }

          await new Promise<void>((resolve, reject) => {
            const agent = new GUIAgent({
              model: new OpenAICompatibleUITarsModel(options.model),
              uiTarsVersion: UITarsModelVersion.V1_0,
'''
if old not in s: raise SystemExit("UI-TARS factory import/model block not found")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("UI_TARS_OPENAI_COMPATIBLE_MODEL_ADAPTER_APPLIED")
