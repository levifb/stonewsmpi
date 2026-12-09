# Imagem do Hugging Face Space. Roda `python app_web.py` lendo grupos.db por indice.
# Hardware CPU basic (2 vCPU / 16 GB), que e gratuito — o app usa ~85 MB.
FROM python:3.12-slim

# O HF roda o container como UID 1000. Criar o usuario ANTES dos COPY (com
# --chown) e a recomendacao oficial e evita erro de permissao na build.
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH
WORKDIR $HOME/app

COPY --chown=user requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt

COPY --chown=user app_web.py rotulador_llm.py caminhos.py exemplos.json grupos_llm.json ./
COPY --chown=user vendor/ ./vendor/
COPY --chown=user grupos.db ./

# LLM_OFFLINE=1: nunca chama a API do Gemini. Os exemplos da vitrine ja tem rotulo
# de IA no cache (grupos_llm.json); o resto usa a heuristica local. Custo zero.
#
# grupos.db faz parte da IMAGEM (nao e dado gravado em runtime), entao o disco
# efemero do Space nao e problema e nao precisa de Persistent Storage pago.
ENV PORT=7860 \
    LLM_OFFLINE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 7860
CMD ["python", "app_web.py"]
