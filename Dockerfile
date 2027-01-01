FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies in their own layer, so a code or data change rebuilds in seconds.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# .dockerignore is an allowlist, so this copies only what the site needs.
COPY . .

RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8050
# Each worker holds its own copy of the data. /dev/shm keeps worker heartbeats off the disk.
CMD ["gunicorn", "dash_app:server", "--bind=0.0.0.0:8050", "--workers=2", "--worker-tmp-dir=/dev/shm", "--access-logfile=-"]
