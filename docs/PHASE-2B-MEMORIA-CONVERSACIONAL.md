# Fase 2B — Memória conversacional e sessões

## Objetivo

Adicionar sessões independentes e recuperação de contexto ao JARVIS, mantendo o SQLite atual e sem apagar, reescrever ou migrar o conteúdo histórico para sessões novas.

## Alterações

- `core/memory.py` inicializa a tabela `sessions` e adiciona a coluna nullable `conversations.session_id` quando ausente.
- A migração é aditiva e transacional: cria estruturas e índices, não reescreve mensagens antigas.
- Mensagens anteriores permanecem com `session_id IS NULL` e são consultáveis por `get_legacy_history()`.
- `create_session()` gera UUIDs independentes.
- `save()` valida papel e sessão, grava mensagens e atualiza atividade/título.
- `get_history()` recupera as últimas mensagens da sessão em ordem cronológica.
- `list_sessions()` fornece metadados e contagem de mensagens.
- OpenAI e Ollama recebem histórico estruturado, respeitando a separação user/assistant.
- O assistente cria uma sessão ao iniciar e aceita o comando local "nova conversa" para separar contextos.
- Limite atual enviado ao modelo: 20 mensagens recentes por solicitação.

## Preservação e recuperação

Backup anterior à migração:
`C:\JARVIS\backups\phase-2b-pre-change-20261211-134303`

O arquivo `jarvis.db.pre-phase-2b.sqlite` é uma cópia consistente do banco anterior à migração, produzida pela API de backup do SQLite.

Registros antigos não são atribuídos artificialmente a uma sessão. Permanecem consultáveis no histórico legado, evitando misturar conversas antigas com uma sessão nova.

## Segurança e limites

- O banco local não é enviado automaticamente a OpenAI/Ollama; apenas o histórico da sessão ativa é incluído quando o provedor está habilitado.
- Histórico fica em texto no SQLite local; proteja o acesso ao Windows e aos arquivos.
- A recuperação atual é por sessão e janela recente; busca semântica, sumarização e políticas de retenção ficam para etapas futuras.
- Testes da memória e da montagem das mensagens não fazem chamadas de rede.
- A credencial OpenAI não está configurada neste computador; o adaptador permanece pronto, mas a conversa real com OpenAI depende da chave no arquivo local .env.

## Validação final

- Compilação Python: aprovada.
- Testes unitários: 17 aprovados, 0 falhas.
- Testes cobrem isolamento de sessões, histórico ordenado, limite de contexto, preservação de histórico legado, migração idempotente, normalização de título e montagem de mensagens para OpenAI/Ollama.
- Imports dos módulos centrais e adaptadores: sem falhas.
- Migração aplicada ao banco real após backup.
- Mensagens antes da migração: 0; depois: 0.
- Comparação dos registros legados com o backup: idêntica.
- Tabela `sessions` e coluna `session_id`: presentes.
- Migração não criou sessões artificiais.
- Arquivo `.env` e modelo Vosk preservados.
- Nenhuma chamada real à OpenAI/Ollama foi feita.
- Nenhum microfone ou loop de voz foi iniciado durante a validação.
