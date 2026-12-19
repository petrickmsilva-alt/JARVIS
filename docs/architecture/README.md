# J.A.R.V.I.S — Arquitetura-base

## Objetivo
Organizar o aplicativo local em módulos independentes, testáveis e substituíveis,
sem interromper os componentes de voz já existentes.

## Camadas e responsabilidades

- main.py: ponto único de inicialização e composição da aplicação.
- core/: contratos, ciclo de vida, serviços e coordenação. Não deve conter
  detalhes de provedores de IA, dispositivos de áudio ou widgets.
- core/contracts/: Protocols que definem fronteiras entre módulos.
- core/services/: configuração, logging e gerenciamento de ciclo de vida.
- ai/: fachada de IA, prompts e adaptadores de provedores.
- voice/: captura de áudio, reconhecimento, palavra de ativação e síntese.
- memory/ (futuro): persistência, sessões, histórico e recuperação contextual.
  Até a migração formal, core/memory.py permanece como implementação ativa.
- automation/: ferramentas e tarefas com permissões explícitas.
- interface/: apresentação e interação; não acessa banco ou provedores
  diretamente, devendo chamar serviços/contratos de core/.
- database/: dados locais. Banco e arquivos de usuário não são artefatos de
  código nem devem ser incluídos em snapshots de fonte.
- models/: modelos locais de terceiros; não mover nem recriar automaticamente.
- tests/: testes unitários e de integração.
- scripts/maintenance/: manutenção segura, diagnóstico e recuperação.
- docs/: decisões, contratos, procedimentos e evidências.

## Regras arquiteturais obrigatórias

1. Preservar compatibilidade com main.py e com os módulos de voz existentes.
2. Nunca sobrescrever .env, banco SQLite, modelos Vosk ou .venv em rotinas
   de instalação, atualização ou recuperação.
3. Configuração sensível vem do ambiente/.env; segredos nunca entram em logs,
   documentação, snapshots ou controle de versão.
4. A interface não contém regra de negócio nem acesso direto a SQL.
5. core/ define contratos; adaptadores concretos ficam nas respectivas
   fronteiras (ai/, voice/, database/).
6. Toda automação que altera arquivos, envia mensagens ou controla aplicativos
   exige autorização e validação de escopo.
7. Falhas de provedor, microfone, rede ou banco devem ser tratadas por módulo,
   sem derrubar componentes independentes quando possível.
8. Testes unitários não devem abrir microfone, falar, chamar serviços externos
   nem modificar o banco real.

## Fluxo atual

voice -> core/assistant -> core/services + ai/engine -> ai/providers
                         -> core/memory (SQLite atual)

## Política de evolução

- Uma mudança arquitetural por etapa lógica.
- Registrar arquivos alterados e motivo.
- Executar compilação, testes unitários e smoke tests após cada etapa.
- Não executar instaladores legados como mecanismo de atualização.

## Core Engine — Fase 2

- Settings centraliza provedor, modelos, timeouts e prompt de sistema.
- AIEngine abstrai OpenAI e Ollama, com fallback offline.
- LifecycleManager encerra recursos em ordem inversa.
- Logging rotativo aplica filtro de redação de credenciais.
- core/memory.py e o schema SQLite permanecem preservados nesta fase.
