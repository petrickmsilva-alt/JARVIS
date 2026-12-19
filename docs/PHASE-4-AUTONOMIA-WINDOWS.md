# Fase 4 — Autonomia e integração com Windows

## Escopo implementado

### Interrupção imediata de fala
- O sintetizador SAPI5 passou a usar loop externo controlado pelo worker.
- O worker verifica o Event de parada durante a síntese e chama `engine.stop()`.
- A thread gráfica não controla objetos COM/SAPI5; apenas sinaliza o Event.
- O stream de microfone continua sendo encerrado cooperativamente pelo worker.

### Escuta contínua opcional
- O modo de voz continua ouvindo a palavra de ativação enquanto estiver ativo.
- Nova preferência visual: **Escuta automática ao abrir**.
- A preferência é persistida em QSettings do Windows.
- Desativada por padrão; quando ativada, o worker de voz inicia após a abertura da interface.
- O áudio não é gravado em arquivo.

### Vozes
- Inventário SAPI5 do computador: Microsoft Maria Desktop (pt-BR, feminina) e Microsoft Zira (en-US, feminina).
- Não foi encontrada voz masculina em português brasileiro.
- Maria permanece como seleção automática preferencial.
- Nenhum pacote de voz, extensão ou serviço de síntese externa foi instalado ou contratado.

### Automação Windows
- Novo serviço `core/services/windows_automation.py`.
- Lista permitida de comandos exatos:
  - abrir bloco de notas;
  - abrir calculadora;
  - abrir explorador de arquivos;
  - abrir painel de controle;
  - abrir configurações;
  - abrir navegador;
  - bloquear computador.
- Aplicativos são iniciados com argumentos fixos e `shell=False`.
- Não existe execução de PowerShell, CMD, comandos arbitrários, argumentos ditados ou texto livre como instrução do sistema.
- Comandos desconhecidos continuam para a IA conversacional; não são executados no Windows.

### Bandeja e inicialização
- Ícone de bandeja com opções Abrir JARVIS e Encerrar JARVIS.
- Fechar a janela oculta a interface na bandeja, quando a bandeja estiver disponível.
- Inicialização com Windows é opcional pelo controle **Iniciar com Windows**.
- O controle cria/remove exclusivamente `JARVIS-Startup.cmd` na pasta Startup do usuário.
- O script usa o Python sem console do ambiente virtual e inicia com argumento `--background`.
- A opção de escuta automática é independente da inicialização com Windows.
- Adicionado bloqueio de instância duplicada com QLockFile e recuperação padrão de lock obsoleto.
- Nenhuma inicialização automática foi ativada durante a implementação.

## Segurança e preservação
- Backup pré-alteração: `backups/phase-4-pre-change-20261211-142523`.
- 7 arquivos fonte/configuração copiados com SHA-256 em `SNAPSHOT-MANIFEST.json`.
- Não houve alteração de `.env`, credencial, banco de conversas, modelo Vosk ou ambiente virtual.
- Nenhum pacote adicional foi instalado.
- Nenhum comando de desligamento/reinicialização foi implementado.
- Ações destrutivas e execução arbitrária permanecem fora da lista permitida.

## Validação
- Compilação de `main.py`, interface, core, IA, voz, testes e scripts: aprovada.
- Suíte unitária: 30 testes, 0 falhas.
- Teste SAPI5 real: fala interrompida pelo Event em aproximadamente 0,9 segundo; sem encerrar o processo.
- Smoke test Qt offscreen: preferências e janela inicializadas; escuta automática e inicialização com Windows permaneceram desativadas.
- No desktop Windows interativo, `QSystemTrayIcon.isSystemTrayAvailable()` retornou `True`.
- O bloqueio de instância foi testado com a aplicação principal ativa; uma segunda inicialização encerrou sem abrir outra janela (`DUPLICATE_INSTANCE_EXIT 0`).
- A aplicação foi reiniciada com o código atualizado; o lock de instância foi criado e a preferência de escuta automática permanece `False`.
- O script `JARVIS-Startup.cmd` não foi criado; inicialização com Windows permanece desativada.
- Não foi realizado reconhecimento de frase humana nem validação auditiva completa após a mudança do loop SAPI5.

## Teste funcional pendente no desktop
1. Abrir JARVIS e clicar em Ativar voz.
2. Dizer JARVIS, aguardar a confirmação e pedir para abrir a calculadora.
3. Durante uma resposta falada, clicar em Parar voz e confirmar que o áudio é cortado.
4. Marcar Escuta automática ao abrir somente se desejar que o microfone seja iniciado junto com a interface.
5. Marcar Iniciar com Windows somente se desejar criar o script na pasta Startup.
6. Fechar a janela para testar a bandeja; encerrar pelo menu de contexto do ícone.

## Observação sobre voz masculina
O sistema não inventa uma voz masculina usando a voz inglesa. Para obter voz masculina pt-BR será necessário instalar uma voz SAPI5 compatível no Windows ou aprovar um mecanismo externo de síntese, considerando conectividade, privacidade e eventuais custos.
