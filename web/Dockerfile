# Imagem do Hugging Face Space. Roda `python app_web.py` lendo grupos.db por indice.
FROM python:3.12-slim

WORKDIR /app

COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt

COPY app_web.py rotulador_llm.py exemplos.json grupos_llm.json ./
COPY vendor/ ./vendor/
COPY grupos.db ./

# LLM_OFFLINE=1: nunca chama a API do Gemini. Os exemplos da vitrine ja tem rotulo
# de IA no cache (grupos_llm.json); o resto usa a heuristica local. Custo zero.
ENV PORT=7860 \
    LLM_OFFLINE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 7860
CMD ["python", "app_web.py"]
