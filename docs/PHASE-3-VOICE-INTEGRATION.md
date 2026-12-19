# Fase 3B — Integração de voz na interface

## Implementação
- Worker QThread dedicado para reconhecimento de voz, Vosk, microfone e síntese SAPI5.
- Captura RawInputStream mono, PCM int16, 16 kHz; callback limitado a fila não bloqueante.
- Modelo Vosk e engine SAPI5 inicializados dentro da thread de voz.
- Botão para iniciar/parar escuta na interface.
- Palavra de ativação e aliases existentes mantidos; fluxo de comando após palavra isolada preservado.
- Respostas da OpenAI e comandos locais são falados e enviados à interface por sinais Qt.
- Histórico de voz recebe contexto inicial da sessão e atualiza a janela/banco pela thread principal.
- Botão parar sinaliza Event compartilhado; stream fecha ao sair do loop. Uma fala já iniciada termina antes de o worker encerrar.
- Erros de microfone/dispositivo são comunicados sem derrubar a janela.
- Nenhum serviço de áudio roda na thread gráfica.

## Limitações explícitas
- O reconhecimento utiliza palavra de ativação em português com o modelo Vosk existente.
- O botão interrompe a escuta; não interrompe no meio uma fala SAPI5 que já esteja em execução.
- Não há gravação persistente do áudio.
- A voz permanece desligada até o usuário pressionar o botão; não fica ouvindo automaticamente ao abrir a aplicação.

## Segurança
- Nenhuma credencial é enviada ao Vosk, ao microfone ou à síntese.
- Chave da API permanece no Settings e nunca é exibida.
- Testes de interface usam mocks; nenhum microfone é aberto em testes automatizados.


## Resultado da validação da integração (2026-12-11)
- Backup pré-alteração: `backups/phase-3b-voice-pre-change-20261211-141302` (6 arquivos).
- Criado `voice/gui_worker.py`: QThread dedicado, contexto conversacional local e sinais de estado/erro/interação.
- Atualizado `voice/listener.py`: Event cooperativo de parada, callback de estado, fila de áudio limitada e encerramento controlado do stream.
- Atualizado `interface/views/main_window.py`: botão Ativar voz/Parar voz, integração com SQLite e proteção contra troca de sessão durante captura.
- Removido alias ambíguo `ja vi` para reduzir ativações acidentais.
- O motor SAPI5 foi inicializado e encontrou duas vozes instaladas; a voz selecionada automaticamente foi Microsoft Maria Desktop - Portuguese(Brazil).
- O dispositivo de entrada padrão foi encontrado; abertura e fechamento do microfone em 16 kHz/mono foram aprovados. O áudio do teste foi descartado, não gravado.
- Teste real de runtime do VoiceWorker: modelo Vosk carregado, estado OUVINDO alcançado, stream aberto e encerrado por Event; sem exceções.
- Compilação aprovada; 23 testes unitários aprovados; smoke test da GUI com botão de voz aprovado.
- Aplicação desktop reiniciada para carregar as alterações.
- Não foi realizado teste de reconhecimento de uma frase humana nem reprodução de fala audível automatizada; validação funcional final de ponta a ponta depende do teste do Diretor na janela.
