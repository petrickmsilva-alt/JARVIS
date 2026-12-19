# Fase 2 — Core Engine

- Data: 2026-12-11
- Snapshot anterior às alterações: C:\\JARVIS\\backups\\phase-2-pre-change-20261211-133123
- Arquivos do baseline preservados: 35 verificados; somente core/assistant.py e docs/architecture/README.md mudaram entre os arquivos já existentes.
- Escopo: configuração central, contratos, logging, ciclo de vida e adaptadores de IA.
- Banco SQLite, arquivo .env, modelo Vosk, ambiente virtual e módulos de áudio foram preservados.

## Entregas

- Settings imutáveis centralizam seleção de provedor, modelos e timeouts com limites seguros.
- Contratos Protocol para provedor de IA, memória e componentes com ciclo de vida.
- Logging rotativo com filtro de redação de possíveis segredos.
- LifecycleManager encerra recursos em ordem inversa e evita encerramento duplicado.
- OpenAIProvider usa SDK já instalado, timeout e uma tentativa de retry.
- OllamaProvider usa endpoint local /api/chat e requests com timeout; não carrega modelos automaticamente.
- AIEngine escolhe o adaptador configurado, faz fallback seguro quando não há credenciais e não registra conteúdo de exceções.
- JarvisAssistant mantém comandos locais e voz existentes e encaminha perguntas não reconhecidas ao AIEngine.
- Testes unitários com unittest, sem dependência de pytest e sem acesso à rede, microfone ou banco real.

## Configuração de IA

Variáveis suportadas no .env:
- AI_PROVIDER=openai | ollama | off (padrão: openai)
- OPENAI_API_KEY (obrigatória para OpenAI; nunca registrar ou compartilhar)
- OPENAI_MODEL=gpt-4o-mini
- OPENAI_TIMEOUT=30
- OLLAMA_URL=http://localhost:11434
- OLLAMA_MODEL=llama3.2
- OLLAMA_TIMEOUT=60
- AI_SYSTEM_PROMPT (opcional)

**Estado observado nesta execução:** OPENAI_API_KEY não está configurada no ambiente/.env. O JARVIS inicia em modo offline e a IA OpenAI permanece desabilitada até o Diretor preencher a variável localmente. Nenhum segredo foi lido para a saída, copiado ou registrado.
Para usar Ollama, o serviço local precisa estar instalado e ativo. O adaptador não instala nem inicia serviços.

## Validação concluída

- Compilação Python (compileall): aprovada para core, ai, tests e voice.
- Testes unitários: 8 aprovados, 0 falhas.
- Imports de 15 módulos centrais e adaptadores: 0 falhas.
- Inicialização dos adaptadores OpenAI SDK e Ollama: aprovada, sem requisições externas.
- Banco SQLite consultado em modo somente leitura; tabelas existentes continuam conversations e sqlite_sequence.
- .env e modelo Vosk confirmados presentes.
- Snapshot: 35 arquivos; nenhuma alteração inesperada nos arquivos preexistentes.
- Nenhuma chamada real à OpenAI/Ollama foi realizada.
- Nenhum teste de microfone, fala ou loop de escuta foi iniciado.

## Limites desta entrega

A integração do provedor está conectada ao fluxo de comandos não reconhecidos, mas ainda depende de credencial OpenAI ou serviço Ollama ativo. A memória atual continua sendo o armazenamento SQLite simples; sessões, recuperação contextual e memória de longo prazo ficam para a próxima etapa, com migração aditiva e preservação dos dados.
