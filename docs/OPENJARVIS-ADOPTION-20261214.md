# Evolução JARVIS — adoção OpenJarvis e memória de longo prazo
Data: 14/12/2026

## Princípio
O OpenJarvis é referência de padrões arquiteturais. O JARVIS existente permanece como produto principal. Nenhuma instalação do OpenJarvis completo, modelo local pesado ou dependência nova foi realizada.

## Etapa anterior — Skills
- Criado core/services/skills.py com biblioteca padrão.
- Criadas cinco Skills: Brobond ERP, estratégia de negócios, engenharia de software, automação Windows e pesquisa.
- O AIEngine carrega no máximo duas Skills relevantes sob demanda.
- Limites: 8 KB por arquivo de Skill e 10.000 caracteres agregados.
- Suíte anterior: 124 testes aprovados.

## Etapa atual — Memória de longo prazo pesquisável
### Funcionalidades
- SQLite com FTS5, sem serviço adicional e sem embeddings/modelo local.
- Tabela saved_memories separada do histórico de conversas.
- Busca textual FTS5 com normalização de acentos e fallback LIKE.
- Recuperação de até quatro memórias relevantes por pergunta, com contexto máximo de 4.200 caracteres.
- Conteúdo recuperado é explicitamente delimitado como dado fornecido pelo usuário, não como instrução executável.
- Deduplicação de registros por conteúdo normalizado.
- Limite de 2.000 caracteres por memória e categorias controladas.
- API para listar e excluir uma memória por ID.
- Nenhuma conversa é automaticamente promovida a memória durável.

### Comandos explícitos
O usuário pode pedir:
- "Jarvis, lembre que [informação]."
- "Guarde na memória que [informação]."
- "Salve na memória que [informação]."
- "Memorize que [informação]."
- "Anote que [informação]."
- "Quero que você lembre que [informação]."

Para consultar:
- "Listar memórias."
- "Listar memórias salvas."
- "Quais memórias você tem?"
- "O que você lembra de mim?"

Os comandos funcionam no campo de texto e no fluxo de voz. A recuperação de contexto também funciona em perguntas por texto e voz.

### Integração
- core/memory.py: schema aditivo, FTS5, gravação explícita, pesquisa, contexto, listagem e exclusão.
- ai/engine.py: aceita memory_context e o injeta no system prompt em chat e tool calling.
- interface/views/main_window.py: gravação e listagem local, e contexto de memória em perguntas por texto.
- voice/gui_worker.py: gravação e listagem por voz, e contexto recuperado em perguntas faladas.
- UI identifica a tecnologia como SQLITE · FTS5.

## Proteção e integridade
- Backup pré-migração: backups/long-term-memory-20261214/jarvis.db.pre-migration.bak.
- Backup dos fontes alterados: backups/long-term-memory-20261214/.
- Migração aditiva executada após confirmar que não havia processo pythonw.exe do JARVIS ativo.
- Antes da migração: 98 conversas e 3 sessões.
- Depois da migração: 98 conversas e 3 sessões.
- Novas memórias na base real após migração: 0. Nenhum dado foi inventado ou salvo.
- FTS5 disponível e ativo.
- PRAGMA integrity_check: ok.
- Nenhuma chave, .env ou segredo foi lido ou modificado.
- Nenhuma dependência foi instalada.
- O aplicativo não foi reiniciado.

## Validação
- py_compile dos arquivos alterados e do script de migração: aprovado.
- Testes específicos de memória, motor de IA e voz: 75 aprovados.
- Suíte completa tests/unit: 135 testes aprovados, 0 falhas.
- Testes cobrem parser de comandos explícitos, deduplicação, busca FTS5, normalização de acentos, limite de contexto, exclusão do índice, preservação de conversas antigas, integração no system prompt e comandos por voz.

## Limitações / próximos passos
- As mudanças de código ainda precisam ser carregadas na próxima inicialização do JARVIS.
- A base já recebeu as tabelas novas; está vazia de memórias duráveis até o usuário pedir para guardar algo.
- Ainda não há interface visual para editar/excluir memórias individualmente; a API local existe, mas uma tela de gestão com confirmação deve ser criada antes de expor exclusões.
- Próxima frente recomendada: telemetria leve e privativa para latência de voz, IA e TTS, erros e uso de RAM; em seguida, painel de gestão da memória e agendador de tarefas somente leitura.
