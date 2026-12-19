from pathlib import Path
p=Path(r"C:\JARVIS\docs\PHASE-8-AGENTE-COMPUTADOR-WEB-ORB.md")
s=p.read_text(encoding="utf-8")
s=s.replace("- Smoke Qt: janela flutuante 540 x 540, sem moldura, esfera com mínimo de 500 x 500; chat, status e botões antigos invisíveis.\n", "- Smoke Qt: janela flutuante 540 x 540, sem moldura, esfera com mínimo de 500 x 500; chat, status e botões antigos invisíveis.\n")
s=s.replace("- Aplicativo reiniciado após a integração; a janela holográfica fica visível e o estado de voz OUVINDO foi confirmado pela UI Automation antes da conversão final para janela flutuante.\n", "- Aplicativo reiniciado após a conversão final; janela flutuante 540 x 540 visível, sem barra de título, com fundo em camada transparente e sem controles textuais visíveis.\n")
p.write_text(s,encoding="utf-8")
print("FINAL_ORB_DOC_OK")
