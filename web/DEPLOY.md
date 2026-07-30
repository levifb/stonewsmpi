# Publicar no Hugging Face Spaces (gratuito)

O Space roda num container Docker com 16 GB de RAM e 50 GB de disco no plano
gratuito. O app usa ~85 MB de RAM e o banco tem 438 MB — sobra folga.

## Antes de comecar

```powershell
pip install huggingface_hub
git lfs install
```

`git-lfs` e obrigatorio: o `grupos.db` tem 438 MB e o git comum nao aguenta.

## 1. Gerar o banco e montar a pasta

```powershell
python web\build_db.py         # so na primeira vez (~10 min, le output/)
python web\preparar_space.py   # monta web\_space\
```

`preparar_space.py` aborta sozinho se achar coluna de telefone/e-mail no banco ou
qualquer arquivo com cara de chave de API. E de proposito.

## 2. Criar o Space

Faca login (interativo — precisa ser voce):

```powershell
huggingface-cli login
```

Depois crie o Space (troque `SEU_USUARIO`):

```powershell
huggingface-cli repo create grupos-economicos --type space --space_sdk docker
```

Ou pela interface: <https://huggingface.co/new-space> → SDK **Docker** → Blank.

## 3. Subir

```powershell
git clone https://huggingface.co/spaces/SEU_USUARIO/grupos-economicos hf-space
cd hf-space
git lfs track "grupos.db"
Copy-Item ..\web\_space\* . -Recurse -Force
git add -A
git commit -m "App de grupos economicos: SQLite + Flask"
git push
```

O push demora — sao 438 MB via LFS. Depois disso o Space builda sozinho
(acompanhe em "Logs" na pagina dele). Primeira build leva alguns minutos;
os deploys seguintes sao rapidos porque so o codigo muda.

URL final: `https://huggingface.co/spaces/SEU_USUARIO/grupos-economicos`

## Atualizar depois

Mudou so o codigo (nao o banco):

```powershell
python web\preparar_space.py
Copy-Item web\_space\app_web.py, web\_space\exemplos.json hf-space\ -Force
cd hf-space; git add -A; git commit -m "ajuste"; git push
```

## Notas

- **Sem chave de API em producao.** O `Dockerfile` fixa `LLM_OFFLINE=1`. Os grupos
  da vitrine ja tem rotulo de IA no `grupos_llm.json`; buscas livres usam a
  heuristica local. Nao ha como um visitante gastar sua cota do Gemini.
- **Sono por inatividade.** O plano gratuito pausa o Space depois de 48 h sem
  acesso. Ele acorda no primeiro clique — como o app nao carrega nada na memoria,
  volta em segundos, nao nos ~3 min da versao local.
- **Se preferir domínio proprio / sem sono:** Fly.io com volume de 3 GB roda o
  mesmo Dockerfile por ~US$3/mes. O `grupos.db` vai pro volume em vez da imagem.
