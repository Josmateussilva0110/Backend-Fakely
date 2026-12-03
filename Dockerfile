FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    # Contêiner: escuta em todas as interfaces; a porta vem de PORT (o Cloud Run define 8080)
    HOST=0.0.0.0

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Executa sem privilégios de root; .models guarda o modelo NLI
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/.models && chown appuser /app/.models
USER appuser

COPY --chown=appuser app ./app
COPY --chown=appuser migrations ./migrations
COPY --chown=appuser alembic.ini .

# O modelo NLI (~1,1 GB) entra na imagem: o contêiner sobe sem baixar nada a cada partida.
# DATABASE_URL de mentira só para as Settings carregarem; nada acessa o banco aqui
RUN DATABASE_URL=sqlite:// python -m app.ml.download_model

# Em execução usa só o que já está no cache da imagem, sem consultar o Hugging Face
ENV HF_HUB_OFFLINE=1

EXPOSE 8000
CMD ["sh", "-c", "python -m alembic upgrade head && python -m app"]
