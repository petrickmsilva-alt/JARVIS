# Fase 8 — Agente de computador, navegador e interface holográfica

Data: 12/12/2026

## Objetivo

Evoluir o JARVIS de um assistente conversacional para um agente capaz de planejar e executar tarefas no Windows, em aplicativos instalados, no sistema de arquivos e na web, mantendo a memória SQLite, o reconhecimento de voz, a voz neural e a esfera reativa.

## Interface holográfica

- A interface principal foi simplificada para uma esfera central de 500 x 500 pixels mínimos, em uma janela transparente, sem moldura e sem barra de título.
- A caixa de conversa, o campo de texto, o botão de envio e a barra lateral ficam ocultos.
- A esfera possui núcleo luminoso, halo, anéis orbitais e 64 pulsos espectrais.
- A esfera reage aos estados de escuta, processamento e fala.
- Um clique esquerdo na esfera ativa ou interrompe a escuta; arrastar com o botão direito reposiciona a esfera.
- Histórico e sessões continuam sendo persistidos no SQLite; as mensagens não são exibidas em caixas.
- O ícone da bandeja continua oferecendo abertura e encerramento do JARVIS.

## Agente de computador

### Planejamento e execução por ferramentas

- OpenAIProvider.generate_with_tools implementa chamadas de ferramentas em múltiplas etapas, com limite de cinco ciclos.
- AIEngine.act encaminha solicitações para o agente quando o provedor oferece tool calling.
- VoiceWorker usa o agente nas solicitações que não são resolvidas pelos comandos locais simples.
- A saída da ferramenta é devolvida ao modelo antes de ele responder ao Diretor.
- O modelo recebe instruções para tratar páginas e documentos como dados não confiáveis e nunca afirmar execução sem retorno positivo da ferramenta.

### Controle do Windows

- Microsoft UI Automation via uiautomation para enumerar janelas, inspecionar controles, acionar controles e preencher campos comuns.
- pywin32 para foco de janelas, teclas e interação de baixo nível.
- Lançamento de aplicativos por allowlist e localização de atalhos no menu Iniciar.
- Combinações de teclas limitadas a uma lista conhecida.
- Campos de autenticação e pagamento não são preenchidos pela automação semântica.

### Arquivos

- Listar diretórios e pesquisar nomes de arquivos.
- Ler arquivos textuais suportados, com limite de tamanho.
- Criar pastas.
- Criar/substituir, copiar, mover e excluir arquivos somente após confirmação explícita.
- Bloqueio de leitura de .env, credenciais, tokens, senhas e chaves privadas.
- Mascaramento de padrões de chaves API, tokens Bearer, tokens GitHub/workspace e blocos de chave privada no texto lido de arquivos e páginas.
- Bloqueio de escrita em diretórios críticos do Windows.
- Exclusão automatizada limitada a arquivos individuais; não há exclusão recursiva de pastas.

## Agente web

- Controle do Chrome via Chrome DevTools Protocol (CDP), em loopback.
- Perfil dedicado e separado do Chrome pessoal: %LOCALAPPDATA%\JARVIS\ChromeProfile.
- Abrir navegador, pesquisar, navegar em URLs HTTP/HTTPS, ler título/texto/links/botões/campos e preencher campos comuns.
- Seletores temporários únicos são anexados ao DOM para permitir interação com os controles identificados.
- Campos de senha, cartão, CVV, token, OTP e outros campos de autenticação/pagamento são bloqueados.
- Cliques em envio de formulários, pagamentos, compras, exclusões e outras ações sensíveis exigem confirmação.
- O formulário preenchido não é enviado automaticamente.
- O Diretor deverá autenticar-se manualmente nos sites no perfil dedicado do JARVIS; o perfil pessoal do Chrome não é copiado nem lido.

## Confirmação por voz

Quando uma operação exige aprovação, o JARVIS mantém a ação pendente e solicita confirmação. Com o wake word, o Diretor pode dizer:
- “JARVIS, confirmo” / “JARVIS, sim” / “JARVIS, autorizo”.
- “JARVIS, cancela” / “JARVIS, não autorizo”.

Uma nova solicitação diferente cancela a ação pendente anterior. A aprovação é vinculada à ação específica e não libera uma sequência genérica de comandos.

## Limites de segurança intencionais

- Não existe ferramenta de shell livre que execute qualquer texto reconhecido.
- PowerShell pode ser aberto como aplicativo, mas o conteúdo de voz não é executado como script arbitrário.
- Não ler ou exibir segredos, credenciais, tokens ou chaves privadas.
- Não preencher automaticamente campos de senha ou dados de pagamento.
- Não confirmar compras, pagamentos, transferências, publicações, exclusões ou envios sem confirmação explícita.
- Diretórios críticos do sistema são protegidos contra alterações automatizadas.

## Dependências

- websockets>=14,<18
- pywin32>=306
- uiautomation>=2.0.20,<3

Versões presentes no ambiente durante a validação: websockets 17.4, pywin32 312 e uiautomation 2.0.29.

## Validação executada

- py_compile dos módulos alterados: aprovado.
- Suíte completa: 80 testes aprovados, zero falhas.
- pip check: nenhum requisito quebrado.
- Smoke Qt: janela flutuante 540 x 540, sem moldura, esfera com mínimo de 500 x 500; chat, status e botões antigos invisíveis.
- Enumeração real de janelas via UI Automation: 8 janelas identificadas.
- Teste real de chamada de ferramentas via OpenAI: o agente recebeu a solicitação para listar janelas e respondeu com a contagem obtida pelo computador.
- Aplicativo reiniciado após a conversão final; janela flutuante 540 x 540 visível, sem barra de título, com fundo em camada transparente e sem controles textuais visíveis.
- Segurança testada para caminhos de credenciais, diretórios críticos, cópia/movimentação/exclusão, cliques sensíveis, confirmação por voz e redação de segredos.

## Validações ainda pendentes no computador

- Primeiro início do Chrome dedicado e autenticação manual nos sites necessários.
- Teste prático de navegação, preenchimento e interação web em um site escolhido pelo Diretor.
- Teste físico por voz de uma ação que exija confirmação e da resposta “JARVIS, confirmo”.

## Preservação

- Nenhuma alteração no banco SQLite, nas sessões ou no histórico.
- Nenhuma alteração em .env ou na chave OpenAI.
- Nenhuma alteração no modelo Vosk.
- Snapshot da fase salvo em backups/phase-8-agent-orb-20261212.
