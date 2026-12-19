# Fase 9 — JARVIS conversacional gratuito

Data: 12/12/2026

## Objetivo

Evoluir o JARVIS existente para conversa contínua em português brasileiro e reduzir a dependência de APIs pagas, preservando a interface orb-only, a memória SQLite, os agentes de navegador/computador e as políticas de autorização.

## Decisões de arquitetura

### Componentes escolhidos

| Camada | Componente | Uso |
|---|---|---|
| Conversa / raciocínio | OpenAI GPT-OSS 120B via Groq Free | Modelo open-weight remoto com tool calling |
| Transcrição | Whisper Large V3 Turbo via Groq Free | Transcrição de fala em português |
| VAD local | Silero VAD ONNX | Detecta fala e fim de turno, com inferência CPU em uma thread |
| Execução web | Browser Use existente | Navegação e tarefas web |
| Coordenação | OpenAgent existente | Delegação de subagentes |
| Controle visual | UI-TARS existente | Interação visual com Windows |
| Voz de saída | Edge TTS existente + SAPI5 local | Voz neural quando disponível; fallback offline |
| Memória | SQLite existente | Histórico e sessões |

Pipecat foi avaliado, mas não será instalado como framework completo nesta fase: o JARVIS já possui um pipeline de áudio próprio e o quickstart do Pipecat combina provedores externos que não são necessários para esta arquitetura. Vamos aproveitar conceitos e componentes pontuais, sem introduzir outra aplicação ou duplicar o runtime.

O Groq é um serviço hospedado, não um projeto open source. O modelo GPT-OSS e o Whisper são modelos de pesos abertos disponibilizados nesse serviço. Na tabela Free publicada, GPT-OSS 120B tem 30 requisições/minuto, 1.000/dia, 8.000 tokens/minuto e 200.000 tokens/dia; Whisper Turbo tem 20 requisições/minuto, 2.000/dia, 7.200 segundos de áudio/hora e 28.800/dia. Os limites exatos da conta prevalecem e podem mudar. Não faremos upgrade: a documentação do Groq informa que é necessário cadastrar método de pagamento para migrar ao Developer tier. A configuração do JARVIS permanece no plano Free e não inclui fallback pago.

## Alterações implementadas

- Novo `GroqProvider`, reutilizando o SDK OpenAI já instalado e a API compatível de Groq.
- Modelo padrão: `openai/gpt-oss-120b`.
- Transcrição padrão: `whisper-large-v3-turbo`.
- `Settings` agora reconhece `AI_PROVIDER=groq`, `GROQ_API_KEY`, `GROQ_MODEL` e `GROQ_TRANSCRIPTION_MODEL`.
- `AIEngine` cria o provedor Groq quando há chave configurada.
- `OpenAgentBridge` e os subagentes Browser Use/UI-TARS também usam o endpoint Groq Free quando esse é o provedor ativo; a chave OpenAI existente não é encaminhada ao subagente.
- A API paga OpenAI é bloqueada quando uma chave existe, salvo autorização explícita `ALLOW_PAID_AI=1`. Com `ALLOW_PAID_AI=0`, o JARVIS não deve consumir a chave OpenAI.
- O arquivo real `.env` não foi lido, exibido nem alterado nesta fase.
- O processo JARVIS que já estava aberto foi preservado para não interromper o microfone; portanto, as alterações de código só entram em vigor após configurar o Groq Free e reiniciar o aplicativo. Até lá, a instância em execução ainda pode estar usando a configuração anterior.
- Novo `scripts/configure_groq.ps1`: solicita a chave com entrada oculta, cria backup do `.env`, atualiza somente as variáveis gerenciadas e não imprime a chave.
- Silero VAD v6.2.3 integrado diretamente via ONNX Runtime 1.32.0, sem PyTorch, torchaudio ou GPU.
- Modelo ONNX baixado e validado por SHA-256: `1a153a22f4509e292a94e67d6f9b85e8deb25b4988682b7e174e65279d8788e3`.
- O endpointing agrupa segmentos Vosk durante pausas naturais: 1 s de silêncio para fechar a fala, 500 ms de pré-roll para preservar o começo e limite de 60 s por segmento em memória.
- Microbenchmark local com 10 s de silêncio sintético: processamento em 0,2503 s (fator de tempo real 0,025; 6,259 ms por bloco de 250 ms). Não substitui medição com fala real.
- Novo `scripts/install_silero_vad.py` baixa o modelo oficial e verifica o SHA-256 antes de substituir o arquivo.
- Novas ferramentas `software_search` e `software_install` usando Windows Package Manager (winget): pesquisa apenas na fonte `winget`, valida o ID retornado, mostra editor/licença antes da instalação e exige confirmação explícita.
- A instalação não usa shell, não aceita automaticamente o contrato de licença do pacote e não realiza pagamentos. O Diretor pode cancelar se houver cobrança ou licença paga.
- Busca real de validação executada para `7zip`: o JARVIS identificou `7zip.7zip`; `winget show` retornou editor Igor Pavlov e licença LGPL-2.1. Nenhum programa foi instalado.
- Novo modo de conversa persistente:
  - Ativação: “Jarvis, modo conversa”.
  - Durante a sessão, frases sem wake word são encaminhadas ao assistente.
  - Encerramento: “encerrar conversa” ou “Jarvis, encerrar conversa”.
  - O modo de espera volta a exigir a palavra de ativação.
  - Aprovações pendentes continuam tendo prioridade e exigem confirmação específica.

## Configuração gratuita

1. Criar uma conta gratuita em https://console.groq.com/.
2. Criar uma chave em https://console.groq.com/keys.
3. Executar no PowerShell:

   ```powershell
   Set-Location C:\JARVIS
   .\scripts\configure_groq.ps1
   ```

4. Colar a chave no prompt oculto. Não enviar a chave pelo chat.
5. Reiniciar o JARVIS.

O script mantém a chave somente na configuração local do computador, cria um backup antes de modificar o arquivo e define `ALLOW_PAID_AI=0`.

## Segurança e custo

- Não foi criada assinatura, plano pago ou nova cobrança.
- Não foi feita chamada real ao Groq porque ainda não há chave Groq fornecida/configurada nesta fase.
- Não compartilhar a chave Groq no chat.
- Não habilitar Developer tier nem configurar método de pagamento.
- Se a quota gratuita acabar, o provedor deve retornar erro de limite; não há fallback automático para OpenAI paga.
- Browser Use e UI-TARS continuam sujeitos aos gates de autorização existentes.
- O microfone não grava permanentemente o ambiente. A sessão de conversa é explícita e pode ser encerrada por voz.
- O Edge TTS usa um serviço online externo sem cobrança direta conhecida, mas depende de disponibilidade da Microsoft; SAPI5 permanece como fallback local.

## Validação executada

- `py_compile` dos módulos alterados: aprovado.
- `tests.unit.test_core_engine`: 23 testes aprovados.
- `tests.unit.test_voice_integration`: 38 testes aprovados.
- `tests.unit.test_vad`: 6 testes aprovados, incluindo inferência com o modelo ONNX real em silêncio, agrupamento de segmentos e pré-roll.
- `tests.unit.test_agent_tools` também valida pesquisa winget, aprovação de instalação, bloqueio de IDs não pesquisados e roteamento Groq do OpenAgent.
- Suíte unitária combinada dos sete módulos principais: **114 testes aprovados, zero falhas**.
- Testes novos cobrem seleção do Groq, endpoint OpenAI-compatible, bloqueio de uso pago da OpenAI, ativação da conversa contínua, encaminhamento sem wake word e encerramento do modo.
- Nenhuma alteração na base SQLite, no histórico, no perfil Chrome ou na interface orb-only.
- Backup inicial dos arquivos-base: `backups/phase9-free-voice-20261212`.
- Snapshot completo do estado de trabalho desta fase (sem `.env` nem banco de dados): `backups/phase9-working-20261212`.

## Pendências conhecidas

1. Configurar uma chave Groq Free no próprio computador e executar um teste real de conversa/tool calling.
2. Medir consumo de CPU/RAM, latência e qualidade do Silero VAD durante conversa real no microfone.
3. Implementar barge-in real para interromper a voz do JARVIS quando o Diretor começar a falar; atualmente a captura é silenciada durante a reprodução.
4. Validar transcrição PT-BR real com Groq Whisper, após configurar a chave gratuita.
5. Validar Browser Use e UI-TARS em tarefas reais após a troca de provedor.
6. Testar instalação real somente quando o Diretor pedir e confirmar um pacote gratuito específico.

## Preservação

- Não alterar `.env` real sem execução do script pelo Diretor.
- Não substituir a interface nem a memória.
- Não reinstalar Browser Use, OpenAgent ou UI-TARS.
- Não ativar inferência local de LLM no computador de 4 GB.
