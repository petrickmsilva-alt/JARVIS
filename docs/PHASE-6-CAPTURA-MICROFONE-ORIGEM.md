# Fase 6 — Captura do microfone na origem

## Objetivo
Corrigir a incompatibilidade entre o formato nativo do endpoint de áudio do Windows e o formato esperado pelo modelo Vosk, sem modificar histórico, sessões, credenciais, banco de dados ou modelos locais.

## Diagnóstico confirmado
- Endpoint selecionado: `Microphone (2- High Definition Audio Device)`.
- API: `Windows WASAPI`.
- Índice encontrado dinamicamente nesta sessão: `12` (não é persistido no código).
- Taxa nativa anunciada pelo endpoint: `44.100 Hz`, mono compatível.
- Permissão de microfone do Windows: `Allow` para aplicativos desktop.
- Endpoint de captura: ativo no registro do Windows.
- Volume mestre do endpoint de captura: `78,0%`; mudo: `False`.
- O teste físico captou blocos de áudio, mas não produziu transcrição inteligível. Os níveis RMS observados permaneceram próximos ao ruído de fundo (média aproximada entre 165 e 180; picos abaixo de 1.700 nas janelas testadas). Não é possível afirmar que a voz física esteja chegando com nível suficiente.

## Implementação
Arquivo alterado: `voice/listener.py`.

1. Seleção do dispositivo pelo nome configurável `JARVIS_INPUT_DEVICE`, priorizando a API WASAPI. Nenhum índice fixo foi codificado.
2. Captura em 44.100 Hz, taxa nativa confirmada para o endpoint.
3. Conversão PCM16 mono em memória de 44.100 Hz para 16.000 Hz, em blocos de 250 ms, antes do Vosk.
4. Vosk permanece em 16.000 Hz, mantendo o formato de destino do modelo local.
5. O fallback de transcrição híbrida recebe WAV mono PCM16 com taxa declarada de 16.000 Hz.
6. O áudio não é gravado em arquivo durante a captura. O fallback externo continua condicionado à baixa confiança e à disponibilidade da função de transcrição configurada.
7. O espectro visual continua sendo calculado a partir do sinal capturado na taxa nativa.

## Preservação
- Não alterados: `.env`, chave OpenAI, SQLite `database/jarvis.db`, conversas, sessões, histórico, modelo Vosk, preferências do Windows e permissões de privacidade.
- Não foram alterados volume ou ganho do Windows.
- Backup pré-alteração: `C:\JARVIS\backups\microphone-origin-pre-change-20261212-073638`.

## Validação automatizada
- `py_compile` dos arquivos alterados: aprovado.
- Testes específicos de voz: 22 aprovados.
- Suíte completa: 45 testes aprovados.
- Teste da função de reamostragem: um bloco de 11.025 amostras a 44.100 Hz gera 4.000 amostras a 16.000 Hz.
- Teste de resolução: confirma que WASAPI é priorizado pelo nome do endpoint, sem índice estático.

## Pendências de validação física e ativação
- A captura abre e recebe blocos, mas as janelas de teste não reconheceram fala. Com volume mestre em 78% e endpoint sem mute, é necessário confirmar se o microfone físico usado está captando a voz e se o usuário falou durante a janela de teste. Não elevar o ganho sem autorização específica.
- A instância atual do JARVIS está residente na bandeja do sistema. O fechamento normal da janela apenas a oculta, conforme `closeEvent`. Para carregar o código novo, usar o menu do ícone da bandeja e escolher **Encerrar JARVIS**; depois abrir novamente `C:\JARVIS\main.py`.


## Correção adicional — confiança ausente na transcrição híbrida (2026-12-12)
- A análise do fluxo identificou que `confidence is None` era tratado como motivo para manter o texto Vosk, embora isso signifique que a qualidade não foi medida.
- Corrigido `voice/listener.py`: quando não há confiança numérica, a transcrição alternativa OpenAI agora é consultada, desde que esteja disponível e exista áudio da frase. Resultados locais com confiança igual ou superior ao limiar continuam sem chamada adicional.
- Adicionado teste `test_missing_confidence_uses_cloud_fallback`.
- Backup pré-alteração: `C:\JARVIS\backups\transcription-confidence-pre-change-20261212-081639`.
- Validação: compilação Python aprovada; 23 testes de voz aprovados; suíte completa com 46 testes aprovados.
- A alteração está salva no código, mas a instância atualmente aberta precisa ser reiniciada para carregar o módulo atualizado. Nenhuma sessão, conversa, configuração ou banco de dados foi alterado.
