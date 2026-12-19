from pathlib import Path
p=Path(r"C:\JARVIS\docs\PHASE-8-AGENTE-COMPUTADOR-WEB-ORB.md")
s=p.read_text(encoding="utf-8")
s=s.replace("- A interface principal foi simplificada para uma esfera central de 500 x 500 pixels mínimos.\n", "- A interface principal foi simplificada para uma esfera central de 500 x 500 pixels mínimos, em uma janela transparente, sem moldura e sem barra de título.\n")
s=s.replace("- Um clique na esfera ativa ou interrompe a escuta.\n", "- Um clique esquerdo na esfera ativa ou interrompe a escuta; arrastar com o botão direito reposiciona a esfera.\n")
s=s.replace("- Smoke Qt: janela 700 x 720, esfera com mínimo de 500 x 500; chat e botões antigos invisíveis.\n", "- Smoke Qt: janela flutuante 540 x 540, sem moldura, esfera com mínimo de 500 x 500; chat, status e botões antigos invisíveis.\n")
s=s.replace("- Aplicativo reiniciado após a integração; janela holográfica visível em 716 x 759 pixels e estado de voz OUVINDO confirmado pela UI Automation.\n", "- Aplicativo reiniciado após a integração; a janela holográfica fica visível e o estado de voz OUVINDO foi confirmado pela UI Automation antes da conversão final para janela flutuante.\n")
p.write_text(s,encoding="utf-8")
print("FLOATING_ORB_DOC_OK")
