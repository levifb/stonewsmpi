# Publicar no Hugging Face Spaces

> ⚠️ **ESTE DOCUMENTO ESTA DESATUALIZADO — nao siga ainda.**
>
> A premissa de que Docker Space e gratuito esta ERRADA. A API do HF responde
> `402 Payment Required`:
>
> > *Static Spaces are free for everyone, but hosting Gradio and Docker Spaces on
> > free cpu-basic requires a PRO subscription.*
>
> Ou seja: Docker Space exige PRO (US$ 9/mes). Só Static Spaces sao gratuitos.
> A doc publica do HF nao menciona isso e a pagina de precos da a entender o
> contrario — o 402 e a fonte real.
>
> Este arquivo sera reescrito assim que a hospedagem for decidida.

O Space roda num container Docker. O plano gratuito (CPU basic) da 2 vCPU, 16 GB de
RAM e 50 GB de disco — o app usa ~85 MB e o banco tem 438 MB, sobra folga.

Comandos verificados com `huggingface_hub 1.26.0`, que ja esta instalado nesta
maquina. **O comando e `hf`** — o antigo `huggingface-cli` foi descontinuado na v1.

---

## Passo 0 — conferir que a pasta esta montada

```powershell
python web\preparar_space.py
```

Deve terminar com `2.051.201 empresas · 630.854 grupos · 5 exemplos`. O script
aborta sozinho se achar coluna de telefone/e-mail no banco ou arquivo com cara de
chave de API.

Isso monta `web\_space\` com os 11 arquivos que o Space precisa (438 MB no total).

## Passo 1 — login

```powershell
hf auth login
```

Abre o navegador, ou aceita um token colado. O token precisa de permissao
**write** — pegue em <https://huggingface.co/settings/tokens>.

Confira com:

```powershell
hf auth whoami
```

## Passo 2 — criar o Space

Troque `SEU_USUARIO` pelo que apareceu no `whoami`:

```powershell
hf repos create SEU_USUARIO/grupos-economicos --type space --sdk docker
```

(Se preferir a interface: <https://huggingface.co/new-space> → SDK **Docker** →
template **Blank**.)

## Passo 3 — subir os arquivos

```powershell
hf upload SEU_USUARIO/grupos-economicos web\_space . --repo-type space --commit-message "App de grupos economicos"
```

Os tres argumentos sao, nessa ordem: **repo**, **pasta local**, **destino no repo**.

Sao 438 MB — o tempo depende da sua banda de upload. O `hf upload` e resumivel: se
cair no meio, rode o mesmo comando de novo que ele continua de onde parou. O Hub
guarda o `grupos.db` como LFS automaticamente.

## Passo 4 — acompanhar a build

Abra `https://huggingface.co/spaces/SEU_USUARIO/grupos-economicos` e veja a aba
**Logs**. A primeira build leva alguns minutos (instala Flask + python-igraph).

Quando o status virar **Running**, o app esta no ar. Teste clicando em
"Grupo Silvio Santos" na vitrine.

---

## Atualizar depois

Mudou so o codigo (nao o banco) — nao precisa reenviar os 438 MB:

```powershell
python web\preparar_space.py
hf upload SEU_USUARIO/grupos-economicos web\_space\app_web.py app_web.py --repo-type space
hf upload SEU_USUARIO/grupos-economicos web\_space\exemplos.json exemplos.json --repo-type space
```

Cada upload dispara uma build nova, que agora e rapida (a camada de dependencias
fica em cache).

## Se der errado

- **Build falha em `pip install`** — veja o log; provavelmente `python-igraph`.
  Nesse caso troque a linha do `Dockerfile` por `FROM python:3.12` (imagem cheia,
  com toolchain de compilacao).
- **Space fica em "Building" pra sempre** — quase sempre e o `app_port`. O
  `README.md` declara `app_port: 7860` e o `Dockerfile` expoe 7860; os dois tem
  que bater.
- **"No such file: grupos.db"** — o upload nao terminou. Rode o Passo 3 de novo.

## Notas

- **Sem chave de API em producao.** O `Dockerfile` fixa `LLM_OFFLINE=1`. Os grupos
  da vitrine ja tem rotulo de IA no `grupos_llm.json`; buscas livres usam a
  heuristica local. Nao ha como um visitante gastar sua cota do Gemini.
- **Sono por inatividade.** O plano gratuito pausa o Space apos 48 h sem acesso.
  Ele acorda no primeiro clique — como nada e carregado na memoria, volta em
  segundos, nao nos ~3 min da versao local.
- **Sem sono / dominio proprio:** Fly.io com volume de 3 GB roda o mesmo
  `Dockerfile` por ~US$3/mes, com o `grupos.db` no volume em vez da imagem.
