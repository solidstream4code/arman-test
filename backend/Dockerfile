# Backend container for Koyeb (Django + Gunicorn)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_DEBUG=false

WORKDIR /app

# Install dependencies first (better layer caching)
COPY requirements.txt .
RUN pip install -r requirements.txt

# App code
COPY . .

# Collect static assets at build time. DJANGO_DEBUG=false ensures collectstatic
# uses WhiteNoise's manifest storage so it matches what's served at runtime.
RUN python manage.py collectstatic --noinput

# Koyeb provides $PORT. Run migrations on boot, then start Gunicorn.
EXPOSE 8000
# Tuned for a small (1 GB) VM: fewer workers + threads for concurrency, and
# recycle workers periodically (--max-requests) to cap memory growth/leaks.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py ensure_admin && gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --worker-class gthread --max-requests 500 --max-requests-jitter 50 --timeout 120"]
