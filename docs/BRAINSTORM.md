# Brainstorm no JARVIS

Peça por texto ou voz: **“JARVIS, faça um brainstorm sobre minha ideia: ...”**. Também funcionam “debate multiagente”, “advogado do diabo” e “conselho de decisão”. O Anjo defende, o Demônio critica e o Juiz apresenta o veredito e os ajustes. Se faltar a ideia, JARVIS deve pedi-la. As três perspectivas são simuladas pelo mesmo modelo em uma resposta, não são agentes independentes. É necessário um provedor de IA configurado e disponível.

A voz padrão é feminina pt-BR (Francisca Neural), mais lenta e grave para uma atmosfera sinistra. A síntese neural depende de conexão e envia o texto ao serviço Edge TTS. Se falhar, usa uma voz feminina pt-BR SAPI5 instalada no Windows, sem o mesmo ajuste de tom; se não houver voz compatível, não há fala. `EDGE_TTS_VOICE` permite substituir a voz neural e `VOICE_ID` selecionar uma voz SAPI5 feminina instalada. Uma configuração existente no arquivo `.env` prevalece sobre o padrão.

Ao executar `start.ps1` no Windows, o arquivo `.env` é criado a partir de `.env.example` se ainda não existir; um `.env` existente nunca é substituído. Configure localmente o provedor e sua chave, sem enviar o arquivo para o GitHub. O instalador legado `install.ps1` reescreve arquivos do projeto e não deve ser usado para atualizar uma instalação existente.
