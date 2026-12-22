# JARVIS Web no Render

A versão web é separada do aplicativo Windows: executa conversa e Brainstorm, mas não instala programas, não acessa arquivos locais e não opera o computador. Não é necessário instalar o desktop para usá-la.

## Criar Web Service

No Render, conecte o repositório e escolha a branch que contém esta implementação. Na tela de configuração:

- **Name:** um nome disponível, por exemplo `jarvis-pessoal`.
- **Language:** Python 3.
- **Branch:** `arena/72a12e8b-jarvis` enquanto esta for a branch publicada (não `main` até que a mudança seja incorporada nela).
- **Region:** Ohio, ou outra de sua preferência.
- **Root Directory:** deixe em branco.
- **Build Command:** `pip install -r requirements-web.txt`
- **Start Command:** `gunicorn web.app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
- **Compute:** Free.

Em **Environment Variables**, configure localmente no painel (nunca no Git ou chat):

| Chave | Valor |
|---|---|
| `PYTHON_VERSION` | `3.11.11` |
| `AI_PROVIDER` | `groq` |
| `GROQ_API_KEY` | sua chave da Groq, criada no serviço deles |
| `JARVIS_WEB_PASSWORD` | uma senha forte e exclusiva de pelo menos 12 caracteres, que será usada no login |
| `JARVIS_SESSION_SECRET` | um valor aleatório secreto de pelo menos 32 caracteres; use Generate no Render |

Opcional: `GROQ_MODEL` altera o modelo. A disponibilidade e eventuais limites ou cobranças dependem do plano e do provedor; a hospedagem grátis não torna a API de IA automaticamente gratuita. O provedor só é consultado ao enviar uma mensagem. A variável `ALLOW_PAID_AI=1` é necessária se optar explicitamente pela API paga OpenAI.

O serviço falha ao iniciar caso a senha ou a chave de sessão não atendam aos limites. Não configure `JARVIS_INSECURE_LOCAL` no Render: a sessão requer HTTPS e cookies seguros. O controle de tentativas é simples, global por processo, reiniciado no deploy/reinício e não substitui proteção antiautomatização, MFA ou um provedor de identidade. Use uma senha forte e não exponha o endereço ou a senha a terceiros. Para invalidar sessões existentes, altere `JARVIS_SESSION_SECRET` no Render; ao trocar senha, altere também essa chave de sessão. Nunca divulgue segredos ou logs com dados sensíveis.

## Uso e limites

O texto é enviado ao provedor configurado. Por padrão, a conversa existe somente na memória da aba e é perdida ao atualizar, fechar a aba ou iniciar outra conversa. Não há banco de dados na versão web nem persistência no Render Free. O Brainstorm é simulado por um modelo e continua integrado às conversas. Se o usuário disser "tenho uma ideia", o assistente pode apresentar Anjo, Demônio e Juiz; não há agentes independentes.

**FALAR** inicia a escuta após permissão explícita e envia a transcrição ao chat automaticamente (se já houver texto no campo, permite revisar antes do envio). No modo provedor, toque novamente para parar a gravação; ela também para após 30 segundos. O botão redondo **Ditar** sempre permite revisar antes de enviar. Escolha o reconhecimento automático, do navegador ou do provedor no painel. O automático usa o navegador quando disponível; caso contrário, usa Groq/OpenAI se configurado. O reconhecimento do navegador pode depender de um serviço externo. No modo provedor, o áudio é enviado ao servidor web e ao provedor de IA para transcrição; pode estar sujeito a limites e custos do serviço. O app não salva gravações em disco. Exige HTTPS, permissão do navegador e um microfone funcional.

**FALAR** habilita a leitura das respostas. O botão **Testar saída de voz** e o botão **Ouvir resposta** ajudam a verificar a reprodução; confira o volume e as permissões do aparelho. Alguns navegadores bloqueiam reprodução automática até uma interação: use **Ouvir resposta**. As vozes são as instaladas no navegador/dispositivo, não uma voz oficial do filme. **Conversa contínua** é uma opção separada: ao abrir a página, o site tenta iniciar automaticamente; o navegador pode exigir um clique em **Iniciar conversa contínua** e a permissão do microfone. Depois disso, o reconhecimento do navegador escuta uma fala por vez, envia cada transcrição ao chat e volta a escutar após a resposta falada. Clique em **Parar conversa contínua** para interromper; ela também para ao sair ou iniciar nova conversa, mas tenta iniciar novamente ao recarregar a página. Não é ativação por palavra-chave: qualquer fala reconhecida pode ser enviada. A escuta pausa durante a resposta para reduzir que o JARVIS ouça a própria voz. A transcrição pode ser processada externamente pelo serviço do navegador; não é o modo de gravação por provedor. O recurso depende da API de reconhecimento do navegador e pode ser interrompido por suas políticas, permissões ou conexão; teste no Chrome do computador e mantenha a página aberta. A reprodução automática de voz também depende do navegador. A fala usa velocidade ligeiramente maior e omite formatação Markdown, sem alterar o texto exibido. Se não houver resposta, confira a mensagem de erro, a configuração do provedor e o deploy no Render; a presença de configuração não valida a chave nem a conexão.

O Render pode colocar o serviço gratuito em repouso após inatividade, causando atraso na primeira resposta. Estado em memória, limites e sessões podem ser afetados por reinicializações, e não há garantia de disponibilidade. Sem armazenamento persistente, não coloque conversas ou dados essenciais somente nessa aba.

### Memória e histórico opcionais

Em **Ajustes**, o usuário pode optar por guardar até 20 mensagens da conversa atual e salvar manualmente preferências para novas mensagens. Ambos ficam no armazenamento local do navegador, sem criptografia, inclusive após sair do site; outros usuários do mesmo perfil do navegador podem lê-los. Não salve dados sensíveis. Não são sincronizados entre dispositivos nem com o aplicativo Windows. As preferências salvas são incluídas no contexto enviado ao provedor de IA em cada mensagem; não são instruções de sistema. O histórico recente também é enviado ao provedor quando a conversa continua. **Apagar conversa salva e atual** e **Apagar preferências** removem os respectivos dados locais; desativar a opção de histórico apaga a cópia salva, mas mantém a conversa na aba. Navegação privada, exclusão de dados do navegador ou bloqueios de armazenamento podem impedir ou apagar esses dados. O app não mantém histórico de múltiplas conversas.

A escolha de voz e velocidade também fica neste navegador quando possível. As vozes dependem do sistema; o app não adiciona nem garante uma voz neural. Use **Ouvir amostra da voz** para escolher. Enquanto o JARVIS fala, **Interromper fala** cancela a reprodução e, se a conversa contínua estiver ativa, volta a escutar. Não há interrupção automática por voz: o microfone pausa durante a reprodução para evitar que ele ouça a si mesmo. Os efeitos do núcleo são decorativos; alguns navegadores fornecem eventos de fronteira da fala para pulsos aproximados, não uma análise real do áudio.

## Teste local (apenas desenvolvimento)

Instale `requirements-web.txt`, defina valores de teste fortes em `JARVIS_SESSION_SECRET` e `JARVIS_WEB_PASSWORD`, e inicie `gunicorn web.app:app --bind 127.0.0.1:8000 --workers 1 --threads 4`. Para testar cookies em HTTP local, somente em sua máquina, configure `JARVIS_INSECURE_LOCAL=1`. Essa variável não pode ser usada em produção. No Windows, use o servidor de testes Flask ou execute o Gunicorn em Linux; o aplicativo desktop continua sendo iniciado pelo `start.ps1`.

## Diagnóstico quando o JARVIS não responde

Na página, **Configuração de IA** indica apenas se existe uma configuração aparente; isso não verifica a chave nem faz uma chamada ao provedor. Se houver falha na mensagem, o JARVIS informa quando possível se houve recusa de autenticação, limite de uso, erro de modelo, conexão ou tempo esgotado. As mensagens são genéricas para não expor segredos. No Render, verifique `AI_PROVIDER=groq` e se `GROQ_API_KEY` tem a chave da Groq — distinta da senha do site. Depois de alterar variáveis, aguarde o redeploy. Nunca envie as chaves ou senhas ao solicitar suporte.

A versão web usa um prazo padrão de 45 segundos para OpenAI/Groq, em vez dos 15 segundos do desktop; `OPENAI_TIMEOUT`, quando definido, continua prevalecendo. As solicitações longas enviam uma quantidade limitada das mensagens mais recentes para não exceder o limite de tamanho do serviço. Isso pode reduzir o contexto disponível em conversas extensas.
