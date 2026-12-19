from pathlib import Path
p=Path(r"C:\JARVIS\docs\PHASE-8-AGENTE-COMPUTADOR-WEB-ORB.md")
s=p.read_text(encoding="utf-8")
s=s.replace("- Bloqueio de leitura de .env, credenciais, tokens, senhas e chaves privadas.\n", "- Bloqueio de leitura de .env, credenciais, tokens, senhas e chaves privadas.\n- Mascaramento de padrões de chaves API, tokens Bearer, tokens GitHub/workspace e blocos de chave privada no texto lido de arquivos e páginas.\n")
s=s.replace("- Segurança testada para caminhos de credenciais, diretórios críticos, cópia/movimentação/exclusão, cliques sensíveis e confirmação por voz.\n", "- Segurança testada para caminhos de credenciais, diretórios críticos, cópia/movimentação/exclusão, cliques sensíveis, confirmação por voz e redação de segredos.\n")
p.write_text(s,encoding="utf-8")
print("PHASE8_DOC_UPDATED")
