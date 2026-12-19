# Correção de roteamento de comandos de voz — 2026-12-12

## Diagnóstico
O VoiceWorker já chamava WindowsAutomation antes da IA, mas a allowlist aceitava apenas formas literais como "abrir calculadora". Imperativos naturais ("abra a calculadora", "abre o navegador") não correspondiam à regra e eram encaminhados à OpenAI.

## Correção
- Normalização de acentos, pontuação e espaços.
- Reconhecimento restrito de verbos: abra, abrir, abre, inicie, iniciar, inicia, execute e executar.
- Remoção de artigos e prefixos conversacionais seguros ("bom dia", "boa tarde", "boa noite", "por favor").
- Alvos permitidos: calculadora, bloco de notas, explorador de arquivos, painel de controle e navegador (incluindo Chrome e Edge como referências ao navegador padrão).
- Continua proibido executar texto livre, argumentos arbitrários ou shell.
- A execução de aplicativos usa subprocess.Popen com lista fixa e shell=False; navegador usa webbrowser.open_new_tab.

## Arquivos alterados
- core/services/windows_automation.py
- tests/unit/test_windows_automation.py
- tests/unit/test_voice_integration.py

## Validação
- py_compile: aprovado.
- Testes específicos de automação e voz: 33 aprovados.
- Suíte completa: 52 testes aprovados, zero falhas.

## Backup
C:\JARVIS\backups\voice-command-routing-pre-change-20261212-083053

## Ativação
A instância já aberta mantém os módulos antigos em memória. Para carregar a correção, encerrar pelo menu da bandeja "Encerrar JARVIS" e abrir novamente C:\JARVIS\main.py pelo atalho/aplicação habitual. Histórico e sessões SQLite não foram alterados pela correção.
