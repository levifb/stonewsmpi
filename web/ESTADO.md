# Onde paramos — 30/07/2026

## Situacao em uma frase

A versao web esta **pronta e testada localmente**. Falta **so decidir onde
hospedar** — o Hugging Face Space com Docker, que era o plano, exige assinatura
PRO paga.

## O que esta funcionando

`python web/app_web.py` sobe em <http://localhost:5001> com o dataset completo.

| | Local (`app.py`) | Web (`app_web.py`) |
|---|---|---|
| RAM | 2.800 MB | **84 MB** |
| Startup | ~3 min | imediato |
| Dados | 690 MB de CSV | 438 MB de SQLite |
| Empresas | 2.051.201 | 2.051.201 |
| Grupos | 630.854 | 630.854 |

Busca responde em 30-350 ms; o pior caso do dataset (grupo de 16.115 empresas)
em 2,3 s. Nada foi amostrado.

## O bloqueio

`hf repos create ... --sdk docker` devolve **402 Payment Required**:

> Static Spaces are free for everyone, but hosting Gradio and Docker Spaces on
> free cpu-basic requires a PRO subscription.

A doc publica do HF nao menciona isso e a pagina de precos sugere o contrario.
O 402 da API e a fonte real. `web/DEPLOY.md` esta marcado como invalido por isso.

Login no HF ja foi feito (usuario `levifb`), `huggingface_hub 1.26.0` instalado.
O comando da v1 e `hf`, nao `huggingface-cli`.

## As tres opcoes em aberto

1. **Google Cloud Run** — free tier permanente (2M req/mes, 360.000 GB-s), um
   portfolio nao chega perto. Usa o Dockerfile que ja existe, zero retrabalho.
   Precisa de conta GCP com cartao (nao cobra dentro do limite). Cold start
   ~10-15 s apos ociosidade.
2. **HF Static Space** — gratis pra sempre, sem cartao, sem sleep, instantaneo.
   Exige reescrever o app pra rodar SQLite no navegador (HTTP Range) e
   pre-computar o refino Louvain no build. **Risco a validar antes:** se o CDN
   do HF serve arquivo LFS com Range request. Se nao servir, o caminho morre.
3. **HF PRO** — US$ 9/mes. Zero retrabalho, sobe hoje com tres comandos.

Render free foi descartado: dorme em 15 min e leva ~1 min pra acordar, ruim
demais para um link de portfolio.

## Para retomar

```powershell
python web\build_db.py        # so se web\grupos.db nao existir (~10 min)
python web\preparar_space.py  # remonta web\_space\ (438 MB)
python web\app_web.py         # http://localhost:5001
```

## O que NAO foi tocado

`app.py`, o pipeline (`src/`) e os dados em `output/` seguem exatamente como
estavam. Branch `main` parada em `83a2286`; todo o trabalho web esta na branch
`web`. Ponto de retorno garantido: `git checkout v1.0-local`.

**Atencao:** `output/` (690 MB) esta no `.gitignore` — o git nao protege esses
arquivos. Vale uma copia externa; regenera-los leva horas de pipeline.
