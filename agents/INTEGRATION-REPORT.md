# JARVIS — integração dos três agentes ao AgentRuntime

**Data:** 12/12/2026  
**Dispositivo:** DESKTOP-HC9D92O · Windows 10 Home  
**Diretório:** `C:\JARVIS`

## Resultado

Os três componentes foram conectados ao fluxo de execução do JARVIS:

1. **OpenAgent** — runtime coordenador de subagentes, executado como processo filho limitado.
2. **Browser Use** — ferramenta de pesquisa e navegação web carregada pelo OpenAgent via MCP.
3. **UI-TARS** — agente visual carregado pelo OpenAgent para tarefas de controle de interface.

O roteamento é exposto ao modelo do JARVIS pelo `AgentRuntime` e acionado pelo fluxo de voz do `VoiceWorker`.

## Arquivos alterados

- `automation/agent_runtime.py`
  - Adicionadas as ferramentas `agent_web_task` e `agent_computer_task`.
  - Inicialização do subagente por `configure_subagents`.
  - Controle visual sempre gera `ApprovalRequired` antes da execução.
- `automation/open_agent_bridge.py`
  - Ponte Python → Node/OpenAgent usando argumentos de processo, sem shell.
  - Credencial recebida em memória a partir de Settings; nunca gravada no relatório.
  - Limite de tarefa de 4.000 caracteres, timeout de 150 segundos e limite de saída.
  - Execução serializada para evitar concorrência no computador de 4 GB.
  - Browser Use usa o perfil isolado já validado e CDP local em `127.0.0.1:9222`.
  - Shell, arquivos, Git, HTTP, fetch e visão autônoma do OpenAgent permanecem desligados.
- `voice/gui_worker.py`
  - Configura os subagentes quando o serviço de voz inicializa, sem alterar a orb.
- `agents/open-agent/apps/cli/src/runtime.ts`
  - Browser Use inicia por `browser-use.exe --cli-mcp`, substituindo o caminho upstream depreciado.
  - Define `BU_CDP_URL` e desativa live screenshots para reduzir carga.
- `agents/open-agent/packages/tools-computer/src/ui-tars-adapter.ts`
  - Compatibilidade de tipos com UI-TARS SDK 1.2.x e normalização de estados novos.

## Ferramentas disponíveis ao JARVIS

| Ferramenta | Agente | Política |
|---|---|---|
| `agent_web_task` | OpenAgent + Browser Use | Pesquisa e navegação; sem shell/arquivos/Git |
| `agent_computer_task` | OpenAgent + UI-TARS | Confirmação explícita antes de controlar mouse/teclado |

O UI-TARS recebe autorização somente depois que o Diretor confirma a tarefa pendente no próprio JARVIS. O processo filho usa `--yes` apenas nesse caminho já confirmado; o modo web não usa `--yes`.

## Validações executadas

- Python `py_compile`: aprovado para AgentRuntime, ponte, VoiceWorker e testes.
- `tests.unit.test_agent_tools`: **21 testes aprovados**.
- TypeScript do CLI OpenAgent: `tsc -p apps/cli/tsconfig.json --noEmit` aprovado.
- Browser Use MCP direto: navegação real para `https://github.com/browser-use/browser-use`, título e URL retornados.
- OpenAgent + Browser Use integrado: navegação real repetida por tarefa headless; OpenAgent retornou título e URL corretos. Marcador: `OPENAGENT_BROWSER_USE_LIVE_VALIDATION_OK`.
- UI-TARS/NutJS: captura de tela real já validada anteriormente (1280 × 768, scaleFactor 1).
- UI-TARS GUIAgent: o loop de controle visual não foi acionado nesta validação porque exigiria autorizar uma tarefa concreta de mouse/teclado. O caminho está implementado e protegido por confirmação; não declarar a execução autônoma completa como testada.
- A suíte integral do OpenAgent continua com as ressalvas Windows registradas no `INSTALL-REPORT.md`; não foi declarada verde.

## Custos

Licenças de código MIT/Apache-2.0. Não foi ativado Browser Use Cloud. O raciocínio do OpenAgent e a inferência visual do UI-TARS usam o provedor/modelo já configurado e podem consumir créditos de API. Não foi criada nem copiada outra chave.

## Integridade

- Memória SQLite e histórico do JARVIS não foram alterados.
- Interface orb-only não foi alterada.
- O processo principal do JARVIS não foi reiniciado.
- Backup pré-integração: `backups/agents-integration-20261212`.

## Verificação final após endurecimento

- O processo filho do OpenAgent recebe somente variáveis essenciais do Windows e a credencial do provedor necessária; o arquivo `.env` do checkout OpenAgent é explicitamente ignorado.
- A chamada real passou pelo próprio `AgentRuntime.execute_tool("agent_web_task", ...)`, não apenas pela ponte: Browser Use abriu o repositório GitHub e devolveu o título e a URL observados.
- Validação final: **47 testes Python aprovados** (ferramentas do agente + integração de voz); `py_compile` aprovado; TypeScript do CLI aprovado com `tsc --noEmit`.
- O JARVIS foi reiniciado para carregar as alterações. A janela `J.A.R.V.I.S | Holographic Interface` foi confirmada pela automação de interface.
- Os daemons de Browser Use usados nos testes foram encerrados de forma controlada; o Chrome isolado permanece disponível.
- Alterações no repositório OpenAgent ainda não foram commitadas: `apps/cli/src/runtime.ts` e `packages/tools-computer/src/ui-tars-adapter.ts`.

## Gate de autorização final

- **Pesquisa/navegação web também exige confirmação explícita** no JARVIS. O Browser Use marca `browser_exec`, `browser_login` e `browser_feedback` como ferramentas que pedem autorização.
- O argumento `--yes` do OpenAgent só é enviado depois que o JARVIS confirma a tarefa pendente; sem confirmação, a ponte recusa a execução.
- UI-TARS mantém a mesma regra para controle visual. Cancelar a confirmação não inicia o subagente.
- Testes finais após essa proteção: **48 testes Python aprovados**; TypeScript e `git diff --check` aprovados.
- Smoke test real após a proteção: o `AgentRuntime` recebeu a solicitação, pediu confirmação, a confirmação foi exercitada no teste benigno e o subagente abriu o repositório GitHub, retornando título e URL.
- O JARVIS foi reiniciado novamente após as alterações finais; a janela holográfica foi confirmada via UI Automation.

### Arquivos finais no checkout OpenAgent

O checkout contém três alterações locais ainda não commitadas:
- `apps/cli/src/runtime.ts`
- `packages/tools-browser/src/browser-use.ts`
- `packages/tools-computer/src/ui-tars-adapter.ts`

A alteração em `tools-browser` eleva `browser_exec`, `browser_login` e `browser_feedback` para nível de aprovação, fechando o caminho de execução web headless sem confirmação do JARVIS.


## UI-TARS — teste real concluído (12/12/2026)

### Resultado

**APROVADO — interação visual real executada.** O teste utilizou uma janela nova e vazia do Bloco de Notas, sem tocar no documento antigo não salvo.

- O AgentRuntime criou a ação pendente `agent_computer_task` e exigiu confirmação explícita.
- A autorização desta tarefa foi consumida por `confirm_pending()` no mesmo AgentRuntime, após a autorização expressa do Diretor nesta conversa.
- O processo OpenAgent foi iniciado com `COMPUTER_USE=1`, `BROWSER_USE=0`, ferramentas de shell/arquivos/Git/HTTP/fetch desativadas e `--yes` somente após a confirmação.
- NutJS capturou a tela em **1280 × 768**.
- UI-TARS interpretou a tela, gerou a ação `click`, e NutJS executou o clique esquerdo em **(268,8; 161,28)**, na área vazia de edição do Notepad.
- Na iteração seguinte, UI-TARS emitiu `finished()`; o SDK encerrou com status `end`.
- Verificação independente após a tarefa: janela em primeiro plano `Sem título - Bloco de Notas`.
- Nenhum texto foi digitado; nenhum arquivo foi aberto, salvo, fechado ou excluído. O documento permaneceu sem alteração.
- O teste restaurou o tamanho anterior da janela Notepad e restaurou as janelas Chrome que haviam sido minimizadas para isolar a captura visual.

### Correções de compatibilidade aplicadas

1. SDK UI-TARS 1.2.3 enviava `stop: null` e outros campos nulos, incompatíveis com a validação do endpoint OpenAI. O adaptador agora subclassifica `UITarsModel` e envia somente parâmetros Chat Completions válidos, sem `stop`, `seed`, `frequency_penalty`, `presence_penalty` ou `thinking` nulos.
2. O adaptador define `UITarsModelVersion.V1_0` e normaliza as respostas do modelo: remove cercas Markdown e comentários finais antes de entregar a ação ao parser UI-TARS.
3. Erros do SDK agora são propagados corretamente; não são convertidos em sucesso nem ocultados.
4. `computer_use_task` permite uma única tentativa visual por execução OpenAgent, impedindo repetições automáticas sobre a área de trabalho.
5. O limite do GUIAgent foi reduzido para **2 ciclos** para tarefas simples, diminuindo latência e consumo de tokens.
6. Tarefas visuais não inicializam Browser Use e não disponibilizam ferramentas de navegador.

### Validação

- **48 testes Python aprovados** (AgentRuntime/ferramentas + integração de voz).
- TypeScript do CLI OpenAgent: `tsc --noEmit` aprovado.
- `git diff --check` aprovado.
- Smoke UI-TARS real: `UI_TARS_REAL_INTERACTION_VALIDATION_OK`.

**Limite ainda não testado:** digitação de texto em aplicativos. Este teste validou captura de tela, clique real do mouse, retorno de conclusão e gate de autorização; não foi digitado texto nem acionada qualquer operação destrutiva.

**Nota de integração:** o smoke foi executado por um processo de teste separado usando o mesmo `AgentRuntime` e a mesma ponte OpenAgent. O processo principal do JARVIS será reiniciado após este teste para carregar as últimas alterações Python na instância de voz.

### Reinicialização da instância principal concluída

- O JARVIS principal foi reiniciado após as alterações Python.
- Janela `J.A.R.V.I.S | Holographic Interface` confirmada pela UI Automation.
- O log registra `VoiceWorker iniciado; provedor=openai; disponível=True` às **11:32:20 de 12/12/2026**.
- Checkout OpenAgent limpo de arquivos temporários de smoke; permanecem quatro arquivos-fonte modificados e não commitados: `apps/cli/src/runtime.ts`, `packages/tools-browser/src/browser-use.ts`, `packages/tools-computer/src/computer-use-tool.ts` e `packages/tools-computer/src/ui-tars-adapter.ts`.
