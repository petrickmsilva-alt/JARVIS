# Brainstorm no JARVIS

O conselho está integrado ao JARVIS por texto e voz: dizer “tenho uma ideia para...” ou “minha ideia é...” pode acionar a análise sem botão. Também é possível pedir explicitamente: **“JARVIS, faça um brainstorm sobre minha ideia: ...”**. Também funcionam “debate multiagente”, “advogado do diabo” e “conselho de decisão”. O Anjo defende, o Demônio critica e o Juiz apresenta o veredito e os ajustes. Se faltar a ideia, JARVIS deve pedi-la. As três perspectivas são simuladas pelo mesmo modelo em uma resposta, não são agentes independentes. É necessário um provedor de IA configurado e disponível.

A voz e o provedor podem ser escolhidos na interface em **Configurar IA e voz**. A síntese neural envia texto ao serviço Edge TTS; o fallback SAPI5 depende de uma voz local compatível. Veja `docs/MELHORIAS-OPERACAO.md` para detalhes de privacidade e instalação.
