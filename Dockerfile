FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend ./backend
COPY sample-data ./sample-data

RUN mkdir -p /app/backend/uploads/audio

EXPOSE 8000

CMD ["sh", "-c", "python -m backend.scripts.seed && uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
