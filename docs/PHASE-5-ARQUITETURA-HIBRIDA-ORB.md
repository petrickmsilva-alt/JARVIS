# Fase 5 — Arquitetura híbrida de voz e esfera espectral

Data: 11/12/2026

## Objetivo
Melhorar a interpretação por voz e dar retorno visual imediato, preservando a interface desktop, memória SQLite, sessões, histórico, automações locais autorizadas e fallback offline.

## Pipeline de voz
1. O microfone captura áudio PCM mono em 16 kHz.
2. Vosk permanece como reconhecimento primário local.
3. O reconhecedor solicita confiança por palavra. Quando a confiança média fica abaixo de 0,62, o segmento limitado a até 15 segundos pode ser transcrito pelo endpoint de áudio da OpenAI usando o modelo configurável OPENAI_TRANSCRIPTION_MODEL (padrão gpt-4o-mini-transcribe).
4. Se a API falhar, não retornar texto ou não estiver disponível, o texto do Vosk é mantido.
5. O texto final é encaminhado ao roteador de comandos locais allowlist ou ao AIEngine com o histórico da sessão.
6. Edge TTS permanece como voz principal e SAPI5 como contingência.

A transcrição em nuvem é condicional: frases reconhecidas com confiança suficiente não são enviadas à API. O áudio é mantido apenas em memória durante o reconhecimento e não é persistido no SQLite nem em arquivos.

## Esfera espectral
- Widget Qt independente VoiceOrb.
- Estados: espera, escutando, reconhecendo, pensando e falando.
- Durante a escuta, 32 bandas de frequência são calculadas a partir do bloco PCM no worker, fora do callback de áudio em tempo real.
- A intensidade do microfone modula o brilho e a expansão da esfera.
- Durante a fala sintetizada, a esfera anima um espectro visual de resposta.
- O processamento espectral usa matemática padrão do Python, sem adicionar dependências pesadas.

## Compreensão conversacional
O VoiceWorker responde localmente a saudações comuns em português e normaliza acentos. Perguntas e frases livres seguem para a IA com o histórico já carregado pela interface. Os comandos Windows continuam passando pela allowlist existente; nenhum comando arbitrário é executado.

## Preservação e segurança
- Nenhuma alteração no banco SQLite, schema ou registros.
- Nenhuma alteração no .env ou exposição de credenciais.
- Nenhuma alteração na allowlist de automação.
- Nenhum áudio salvo em disco.
- Snapshot pré-alteração: backups/phase-5-hybrid-orb-pre-change-20261211-145109.

## Validação
- Compilação Python: aprovada.
- Testes automatizados: 43 aprovados.
- Smoke Qt da esfera: aprovado.
- Smoke Qt da janela principal: aprovado; três sessões existentes carregadas.
- Smoke do VoiceWorker com o microfone físico: modelo carregado, estado OUVINDO alcançado e encerramento limpo, sem falhas de áudio.
- Captura física de 10 segundos em 16 kHz mono: Vosk produziu confiança média de 0,7368. A frase pretendida pelo falante ainda precisa ser confirmada, portanto este ensaio não mede a taxa de acerto da fala do Diretor.
- Endpoint OpenAI de transcrição exercitado com áudio capturado ao vivo; resposta não vazia recebida.
- Caminho de contingência `_improve_transcription` exercitado com o mesmo áudio e limiar temporário de teste (1,01), confirmando chamada e retorno da transcrição em nuvem. O limiar de produção permaneceu em 0,62.
- Como a confiança observada (0,7368) ficou acima do limiar de produção, o fallback automático não seria acionado nessa amostra sem alteração de configuração.
- Áudio mantido apenas em memória durante o teste; nenhum arquivo de áudio foi criado.