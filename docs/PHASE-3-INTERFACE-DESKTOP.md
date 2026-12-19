# Fase 3 — Interface Desktop e Interação

## Objetivo
Entregar uma interface desktop PySide6 para conversar com o JARVIS, usando o AI Engine já existente e persistência SQLite por sessão.

## Entregas desta etapa
- Janela desktop com identidade visual escura e acentos ciano.
- Navegação por sessões e criação de novas conversas.
- Histórico persistido no banco existente.
- Comunicação com OpenAI fora da thread da interface, evitando congelamento durante a requisição.
- Estado visual de conexão, processamento e falha.
- Credencial carregada por Settings/config.py; nunca exibida na interface ou nos logs.
- Inicialização pelo main.py e start.ps1 existentes.

## Segurança e preservação
- Não alterar .env, banco existente, modelo Vosk ou ambiente virtual.
- O histórico é consultado e salvo pela thread principal; o worker de IA recebe apenas uma cópia dos últimos 20 registros.
- O worker cria e fecha seu próprio AIEngine.
- A interface não expõe a chave da API.
- A voz permanece preservada como módulo existente; integração não bloqueante com controles de microfone será uma subetapa separada após validação da interface.

## Validação
Executar compileall, suíte unitária, smoke test PySide6 em modo offscreen e teste de importação da janela.


## Resultado da execução inicial (2026-12-11)
- Snapshot de segurança criado em `backups/phase-3-pre-change-20261211-140702` (36 arquivos; sem .env, banco, modelos ou ambiente virtual).
- Interface PySide6 implementada em `interface/views/main_window.py`.
- Inicialização desktop implementada em `interface/app.py`; `main.py` direciona para a GUI.
- Chat usa AIWorker em thread separada; histórico é lido e gravado na thread principal.
- Sessões anteriores são restauradas ao iniciar; nova conversa mantém isolamento.
- Compilação Python aprovada.
- Suíte unitária: 17/17 aprovados.
- Smoke test Qt offscreen: aprovado.
- Restauração de sessão e isolamento de nova sessão: aprovados em banco temporário.
- Aplicação iniciada pelo pythonw no dispositivo remoto; processos pythonw com main.py foram observados.
- Não houve chamada de API no smoke test; a conexão real com OpenAI já havia sido validada separadamente.
- Voz ainda não foi conectada aos controles da GUI. Próxima subetapa: integrar captura de áudio e síntese em workers canceláveis, com botão de microfone e estados de escuta/fala, sem bloquear a interface.
