# SignalForge learning portal. Build and run with: docker compose up -d --build  (from this folder)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SIGNALFORGE_HOME=/data \
    SIGNALFORGE_PORTAL_HOST=0.0.0.0 \
    SIGNALFORGE_PORTAL_PORT=8088

WORKDIR /app
COPY requirements-portal.txt .
RUN pip install --no-cache-dir -r requirements-portal.txt

COPY signalforge ./signalforge
COPY *.md ./

# The portal runs the learner's code: never as root.
RUN useradd --uid 10001 --create-home learner && mkdir -p /data && chown learner /data
USER learner

EXPOSE 8088
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8088/api/overview', timeout=4)"
CMD ["python", "-m", "signalforge", "portal"]
