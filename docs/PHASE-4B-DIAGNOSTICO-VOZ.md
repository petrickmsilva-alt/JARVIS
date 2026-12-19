# Fase 4B — Diagnóstico e confiabilidade de voz

## Diagnóstico comprovado no computador

- Configuração OpenAI: provedor `openai`, modelo `gpt-4o-mini`, credencial presente. O conteúdo e o valor da chave não foram exibidos nem registrados.
- Consulta de autenticação/modelos OpenAI: 1,476 s.
- Chamada real curta ao modelo: 2,173 s, resposta válida.
- Carregamento do modelo Vosk: 1,937 s.
- Inicialização do reconhecedor Vosk: 0,195 s.
- Dispositivo padrão de entrada encontrado; 44,1 kHz, dois canais disponíveis.
- Memória livre observada durante diagnóstico: aproximadamente 500 MB de 4 GB instalados.
- O serviço de voz atingiu o estado `OUVINDO — DIGA JARVIS`, abriu a captura e encerrou cooperativamente sem exceções.

## Causa provável da demora e ausência de feedback

O listener anterior acumulava até 40 blocos de 0,5 s (20 segundos de áudio) e só mostrava o texto depois do resultado final do Vosk. Se o computador ficasse momentaneamente atrasado, a fila poderia manter áudio antigo; enquanto isso, o usuário não tinha indicação visual do que estava sendo reconhecido.

O reconhecimento também aguarda o Vosk finalizar a frase, normalmente após uma pausa. O programa não mostrava as hipóteses parciais, o que fazia parecer que o microfone não estava ouvindo.

A API OpenAI foi testada diretamente e respondeu em aproximadamente 2,17 s; não foi identificada falha de autenticação ou indisponibilidade nesse teste.

## Correções implementadas

### Reconhecimento e captura
- Blocos de áudio reduzidos de 8.000 para 4.000 frames (500 ms para 250 ms).
- Fila limitada reduzida de 40 para 12 blocos (buffer máximo aproximado de 3 segundos, antes 20 segundos).
- Mantida a política não bloqueante de descartar o bloco mais antigo quando a fila enche.
- O listener agora exibe hipóteses parciais: `OUVINDO: ...`.
- Ao fechar uma frase, exibe `RECONHECIDO: ...`.
- Se não detectar palavra de ativação, exibe `NÃO ATIVADO: ...`; não executa comandos parciais ou não ativados.
- Palavra isolada continua exigindo uma pausa para confirmar a ativação. Depois da confirmação, fale o comando.

### OpenAI
- Timeout padrão reduzido de 30 para 15 segundos.
- Retry automático do SDK desativado para impedir que uma tentativa lenta seja repetida e dobre a espera.
- Logs de voz agora registram disponibilidade do provedor e duração da consulta, sem registrar prompt, resposta ou credencial.

### Voz neural masculina
- Instalado `edge-tts 7.4.2` no ambiente virtual do JARVIS.
- Voz confirmada: `pt-BR-AntonioNeural`.
- Síntese online Microsoft Edge TTS conectada ao mecanismo de áudio nativo MCI do Windows.
- A voz local SAPI5 (Maria) permanece como fallback se o serviço online falhar.
- Timeout de síntese limitado a 6,5 segundos; sem retries automáticos.
- Áudio temporário MP3 é removido após reprodução.
- Interrupção durante geração e reprodução respeita o Event de parada.
- O fluxo Edge TTS encerra explicitamente o gerador assíncrono para fechar a sessão de rede corretamente.

## Testes e resultados

- Compilação Python: aprovada.
- Suíte unitária: 35 testes aprovados, 0 falhas.
- Teste real de voz AntonioNeural e reprodução MCI: aprovado; frase curta reproduzida integralmente em 6,91 s incluindo geração e fala.
- Teste real de interrupção durante áudio neural: interrompido em 3,77 s totais, sem warnings de sessão de rede após correção de fechamento do stream.
- Teste real do VoiceWorker: carregou Vosk, alcançou estado de escuta, abriu captura e encerrou sem exceções.
- Teste OpenAI real: autenticação aprovada; resposta curta aprovada em 2,17 s.
- Teste de microfone não armazenou áudio nem conteúdo de fala.
- Backup pré-alteração: `backups/phase-4b-diagnostics-pre-change-20261211-143422` (7 arquivos, manifesto SHA-256).

## Segurança e privacidade
- A voz neural Edge TTS envia o texto a ser falado ao serviço online da Microsoft. O Diretor autorizou explicitamente esse uso.
- Se a internet ou o serviço estiver indisponível, o JARVIS usa a voz SAPI5 local.
- Nenhuma credencial foi impressa, modificada ou adicionada ao log.
- O arquivo `.env` real e o banco SQLite não foram alterados nesta fase.
- A dependência foi adicionada a `requirements.txt`; `.env.example` documenta a voz padrão.

## Validação humana final pendente

O pipeline de software, o microfone e o worker foram testados, mas não é possível confirmar a pronúncia e o reconhecimento da voz do Diretor sem uma frase falada ao microfone no ambiente real.

Ao testar, observe a barra de status:
- `OUVINDO: ...`: Vosk está reconhecendo palavras em tempo real.
- `RECONHECIDO: ...`: frase fechada e reconhecida.
- `PALAVRA DE ATIVAÇÃO DETECTADA`: JARVIS identificou a palavra.
- `CONSULTANDO OPENAI`: pergunta enviada ao modelo.
- `IA RESPONDEU EM ...s`: resposta recebida.
- `JARVIS FALANDO`: síntese de voz em execução.
- `NÃO ATIVADO: ...`: o Vosk ouviu, mas não identificou a palavra de ativação.
