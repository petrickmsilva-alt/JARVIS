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

O texto é enviado ao provedor configurado; a conversa existe somente na memória da aba e é perdida ao atualizar, fechar a aba ou iniciar outra conversa. Não há banco de dados na versão web nem persistência no Render Free. O Brainstorm é simulado por um modelo e continua integrado às conversas. Se o usuário disser "tenho uma ideia", o assistente pode apresentar Anjo, Demônio e Juiz; não há agentes independentes.

O botão **Ditar** utiliza o reconhecimento de fala fornecido pelo navegador, exige permissão de microfone e HTTPS e não envia automaticamente a mensagem. O navegador ou seu fornecedor pode enviar o áudio a um serviço externo. Ele não é o mecanismo de transcrição do aplicativo Windows e pode não funcionar em todos os navegadores. **Ler respostas em voz alta** utiliza as vozes instaladas no navegador/dispositivo, não a voz neural Windows nem uma voz oficial de filme. O navegador precisa estar aberto; não existe ativação contínua por palavra-chave.

O Render pode colocar o serviço gratuito em repouso após inatividade, causando atraso na primeira resposta. Estado em memória, limites e sessões podem ser afetados por reinicializações, e não há garantia de disponibilidade. Sem armazenamento persistente, não coloque conversas ou dados essenciais somente nessa aba.

## Teste local (apenas desenvolvimento)

Instale `requirements-web.txt`, defina valores de teste fortes em `JARVIS_SESSION_SECRET` e `JARVIS_WEB_PASSWORD`, e inicie `gunicorn web.app:app --bind 127.0.0.1:8000 --workers 1 --threads 4`. Para testar cookies em HTTP local, somente em sua máquina, configure `JARVIS_INSECURE_LOCAL=1`. Essa variável não pode ser usada em produção. No Windows, use o servidor de testes Flask ou execute o Gunicorn em Linux; o aplicativo desktop continua sendo iniciado pelo `start.ps1`.

## Diagnóstico quando o JARVIS não responde

Na página, **Configuração de IA** indica apenas se existe uma configuração aparente; isso não verifica a chave nem faz uma chamada ao provedor. Se houver falha na mensagem, o JARVIS informa quando possível se houve recusa de autenticação, limite de uso, erro de modelo, conexão ou tempo esgotado. As mensagens são genéricas para não expor segredos. No Render, verifique `AI_PROVIDER=groq` e se `GROQ_API_KEY` tem a chave da Groq — distinta da senha do site. Depois de alterar variáveis, aguarde o redeploy. Nunca envie as chaves ou senhas ao solicitar suporte.

A versão web usa um prazo padrão de 45 segundos para OpenAI/Groq, em vez dos 15 segundos do desktop; `OPENAI_TIMEOUT`, quando definido, continua prevalecendo. As solicitações longas enviam uma quantidade limitada das mensagens mais recentes para não exceder o limite de tamanho do serviço. Isso pode reduzir o contexto disponível em conversas extensas.
