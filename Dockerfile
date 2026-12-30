FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ALLOWED_HOSTS=localhost,127.0.0.1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend ./backend
COPY sample-data ./sample-data

RUN mkdir -p /app/backend/uploads/audio

EXPOSE 8000

CMD ["sh", "-c", "python backend/manage.py migrate --noinput && python backend/manage.py seed && gunicorn --chdir backend config.wsgi --workers 1 --threads 4 --bind 0.0.0.0:${PORT:-8000}"]
