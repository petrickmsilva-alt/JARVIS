from pathlib import Path
p=Path(r"C:\JARVIS\docs\PHASE-8-AGENTE-COMPUTADOR-WEB-ORB.md")
s=p.read_text(encoding="utf-8")
s=s.replace("Suíte completa: 78 testes aprovados, zero falhas.", "Suíte completa: 80 testes aprovados, zero falhas.")
s=s.replace("- Teste real de chamada de ferramentas via OpenAI: o agente recebeu a solicitação para listar janelas e respondeu com a contagem obtida pelo computador.\n", "- Teste real de chamada de ferramentas via OpenAI: o agente recebeu a solicitação para listar janelas e respondeu com a contagem obtida pelo computador.\n- Aplicativo reiniciado após a integração; janela holográfica visível em 716 x 759 pixels e estado de voz OUVINDO confirmado pela UI Automation.\n")
s=s.replace("- Abrir a nova instância visual do JARVIS após encerrar as instâncias antigas.\n", "")
p.write_text(s,encoding="utf-8")
print("PHASE8_DOC_FINALIZED")
