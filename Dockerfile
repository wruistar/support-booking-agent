FROM python:3.12-slim

WORKDIR /app
COPY app/ ./app/
COPY data/ ./data/
COPY static/ ./static/

ENV HOST=0.0.0.0 \
    PORT=8080 \
    PYTHONUNBUFFERED=1 \
    LLM_MODE=mock \
    DB_PATH=/app/data/agent.sqlite3

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz')" || exit 1

CMD ["python3", "app/server.py"]
