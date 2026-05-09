# ─────────────────────────────────────────────────────────────
# Stage 1 : Builder — installe les dépendances
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Copier uniquement requirements pour profiter du cache Docker
COPY app/requirements.txt .

# Installer dans un dossier isolé (pas dans le système)
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ─────────────────────────────────────────────────────────────
# Stage 2 : Runtime — image finale légère (pas d'outils de build)
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# Bonne pratique sécurité : ne pas tourner en root
RUN useradd --create-home --shell /bin/bash appuser
USER appuser
WORKDIR /home/appuser

# Copier les dépendances installées depuis le builder
COPY --from=builder /install /usr/local

# Copier le code de l'application
COPY --chown=appuser:appuser app/ ./app/

# Port exposé par uvicorn
EXPOSE 8000

# Healthcheck intégré à l'image
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Commande de démarrage
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
