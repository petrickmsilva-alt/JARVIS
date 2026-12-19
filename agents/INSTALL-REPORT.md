# JARVIS — instalação de agentes open-source

**Data:** 12/12/2026  
**Dispositivo:** DESKTOP-HC9D92O · Windows 10 Home  
**Escopo:** instalação isolada e provas de funcionamento. O núcleo e a esfera holográfica do JARVIS não foram modificados.

## 1. Browser Use

- Repositório: https://github.com/browser-use/browser-use
- Licença: MIT
- Versão instalada: 1.0.12
- Python: 3.14.6
- Ambiente: `C:\\JARVIS\\agents\\browser-use\\.venv`
- Perfil de navegador isolado: `C:\\JARVIS\\agents\\browser-use\\profile`
- Verificações: imports aprovados; `pip check` sem dependências quebradas; `browser-use --doctor` reconheceu Chrome 158.
- Integração MCP: conectou via OpenAgent BrowserUseTools e expôs 4 ferramentas: `browser_exec`, `browser_screenshot`, `browser_login`, `browser_feedback`.
- Navegação real: aprovada. Browser Use abriu https://github.com/browser-use/browser-use no Chrome local e retornou URL, título e dimensões da página.
- Para Chrome local com depuração explícita, a configuração validada foi `browser-use.exe --cli-mcp` com `BU_CDP_URL=http://127.0.0.1:9222`.
- Não foi usada Browser Use Cloud nem chave de cloud.

## 2. OpenAgent

- Repositório: https://github.com/muhtalhakhan/open-agent
- Licença: MIT
- Diretório: `C:\\JARVIS\\agents\\open-agent`
- Dependências base: 451 pacotes instalados.
- UI-TARS SDK e operador: 162 pacotes adicionais, instalados sem alterar `package.json` ou `package-lock.json`.
- Build: **aprovado**, `npm run build` terminou com exit code 0.
- Integração Browser Use: a classe `BrowserUseTools` conectou ao MCP e a prova real de navegação foi aprovada.
- Smoke test preservado em: `C:\\JARVIS\\agents\\smoke-browser-use.mjs`.
- Atenção: o runtime original do OpenAgent ainda usa `python -m browser_use.mcp`, que a versão 1.0.12 marca como interface depreciada. A configuração moderna validada usa `browser-use.exe --cli-mcp` e `BU_CDP_URL`. A atualização permanente do runtime e a integração com o roteador de voz do JARVIS permanecem pendentes.

## 3. UI-TARS

- Repositório Desktop original: https://github.com/bytedance/UI-TARS-desktop
- Licença: Apache-2.0.
- O repositório Desktop oficial está arquivado; por isso não foi instalado como aplicativo de produção.
- Foram instalados no OpenAgent os pacotes `@ui-tars/sdk@1.2.3` e `@ui-tars/operator-nut-js@1.2.3`.
- Imports dos dois pacotes: aprovados.
- Operador NutJS: captura real de tela aprovada, 1280 × 768, scaleFactor 1.
- O loop autônomo de visão/ação com modelo ainda não foi executado. Ele exige um modelo multimodal compatível e consome créditos de API quando usa provedor remoto.

## 4. Testes e ressalvas

- OpenAgent build: aprovado.
- OpenAgent `tools-browser`: 23 testes aprovados, 1 teste live ignorado.
- OpenAgent `agent`: 212 testes aprovados.
- OpenAgent `web`: 63 testes aprovados.
- OpenAgent `automation`: 146 testes aprovados.
- OpenAgent `providers`: 126 testes aprovados.
- OpenAgent `memory`: 22 testes aprovados.
- OpenAgent `context`: 9 testes aprovados.
- OpenAgent `security`: 15 testes aprovados.
- A suíte completa não ficou verde no Windows: houve falhas em testes de hooks com timeout de 100 ms/EPERM em diretórios temporários e em testes que esperam separadores POSIX `/`, enquanto o Windows retorna `\\`. Um teste de screenshot também espera que o peer UI-TARS esteja ausente, mas ele foi instalado intencionalmente. A execução completa foi interrompida após 435 s; não declarar a suíte integral aprovada.
- Os scripts de instalação de `better-sqlite3` e `esbuild` foram bloqueados pela política npm de scripts; ainda assim, o smoke test confirmou importação do better-sqlite3 e transformação pelo esbuild.

## 5. Custos e estado de segurança

- As licenças dos códigos instalados são gratuitas (MIT/Apache-2.0).
- Não foi contratado plano externo nem ativado Browser Use Cloud.
- Chamadas de raciocínio/visão a modelos remotos não são gratuitas; usam créditos do provedor configurado.
- O perfil Browser Use é separado do Chrome pessoal.
- Nenhuma chave foi copiada para este relatório.
- O núcleo do JARVIS, a memória SQLite e a interface orb-only não foram alterados.

## 6. Próxima fase pendente

1. Atualizar a configuração do OpenAgent para iniciar Browser Use com `browser-use.exe --cli-mcp` e o CDP local.
2. Conectar o OpenAgent como subagente do AgentRuntime do JARVIS, sem shell irrestrito.
3. Integrar o UI-TARS como ferramenta visual opcional, com confirmação explícita para ações sensíveis.
4. Testar o fluxo completo por voz e confirmar que a orb permanece inalterada.

## 7. Integração ao AgentRuntime — 12/12/2026

A integração foi implementada. Consulte o relatório completo em `agents/INTEGRATION-REPORT.md`.

- `AgentRuntime` agora disponibiliza `agent_web_task` (OpenAgent + Browser Use) e `agent_computer_task` (OpenAgent + UI-TARS).
- `VoiceWorker` configura os subagentes usando as configurações já carregadas pelo JARVIS; nenhuma chave é duplicada em arquivo.
- Browser Use MCP usa `browser-use.exe --cli-mcp`, `BU_CDP_URL=http://127.0.0.1:9222` e o perfil isolado já validado.
- OpenAgent permanece sem shell, ferramentas de arquivos, Git, HTTP ou fetch.
- UI-TARS exige confirmação explícita do Diretor no JARVIS antes de qualquer tarefa de controle visual.
- Python: 21 testes do módulo de ferramentas aprovados.
- TypeScript: verificação do CLI OpenAgent com `tsc --noEmit` aprovada.
- Navegação real via OpenAgent + Browser Use aprovada; título e URL do repositório GitHub foram retornados.
- UI-TARS screenshot/NutJS validado; loop autônomo de mouse/teclado permanece sem teste real até existir uma tarefa concreta confirmada.
- A orb, SQLite e histórico não foram modificados; o JARVIS principal não foi reiniciado.
- Backup: `backups/agents-integration-20261212`.

### Validação final consolidada

- Testes finais combinados: **47 aprovados** — 21 do módulo de ferramentas/AgentRuntime e 26 da integração de voz.
- O TypeScript do CLI OpenAgent passou novamente após a compatibilidade UI-TARS 1.2.x.
- O smoke test real foi executado pela ferramenta `agent_web_task` do próprio AgentRuntime; Browser Use abriu o GitHub e devolveu o título e URL exatos.
- Ambiente do subagente endurecido: somente variáveis essenciais do Windows e a credencial OpenAI necessária; checkout `.env` do OpenAgent não é carregado.
- JARVIS reiniciado e janela holográfica confirmada pela automação de interface.
- Ver detalhes em `agents/INTEGRATION-REPORT.md`.

### Autorização explícita e revalidação

- Pesquisa/navegação web e controle visual agora exigem confirmação explícita do JARVIS antes de iniciar qualquer subagente.
- `browser_exec`, `browser_login` e `browser_feedback` estão marcados como operações que exigem aprovação no OpenAgent.
- `--yes` só é acrescentado ao processo OpenAgent depois da confirmação recebida pelo AgentRuntime; a ponte também recusa chamadas sem `approved=True`.
- Testes finais atualizados: **48 aprovados** (22 do AgentRuntime/ferramentas e 26 de voz).
- O smoke real após o gate foi concluído: a solicitação passou pelo AgentRuntime, confirmou a tarefa e navegou até o GitHub.
- JARVIS reiniciado após a proteção final; a orb holográfica foi novamente localizada pela UI Automation.

- Checkout OpenAgent: três arquivos modificados localmente e ainda não commitados (`apps/cli/src/runtime.ts`, `packages/tools-browser/src/browser-use.ts`, `packages/tools-computer/src/ui-tars-adapter.ts`). O gate de aprovação também foi aplicado diretamente às ferramentas Browser Use sensíveis.


## UI-TARS — validação real concluída

- **Aprovado:** UI-TARS/NutJS capturou a tela (1280 × 768), executou um clique real na área vazia do Bloco de Notas e encerrou com `finished()`.
- A janela `Sem título - Bloco de Notas` foi confirmada em primeiro plano após a interação. Nenhum texto foi digitado e nenhum arquivo foi alterado.
- Correção aplicada para a API OpenAI: adaptador compatível com Chat Completions remove campos nulos rejeitados (`stop: null` etc.) e normaliza cercas Markdown/comentários do output UI-TARS antes do parser de ações.
- Limite visual: duas iterações por tarefa simples; uma tentativa de controle por execução OpenAgent; erros do SDK são propagados.
- Isolamento: durante o screenshot, janelas Chrome foram minimizadas; Browser Use e ferramentas de shell/arquivos/Git/HTTP/fetch ficaram desligadas no modo UI-TARS. Janelas e tamanho original do Notepad foram restaurados ao fim.
- Validação final: **48 testes Python aprovados**, TypeScript do CLI aprovado e `git diff --check` aprovado.
- A execução de smoke usou o mesmo AgentRuntime/ponte OpenAgent, em processo de teste separado; a instância principal de voz será reiniciada para carregar as últimas alterações Python.

- JARVIS principal reiniciado após as alterações; janela holográfica ativa e `VoiceWorker` confirmado no log às 11:32:20 (12/12/2026), provedor OpenAI disponível.
