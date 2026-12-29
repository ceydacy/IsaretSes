FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 APP_ENV=production
WORKDIR /app
COPY requirements-backend.txt /app/requirements-backend.txt
COPY deploy/requirements-deploy.txt /app/deploy/requirements-deploy.txt
RUN python -m pip install --no-cache-dir -r /app/deploy/requirements-deploy.txt \
    && python -m pip check
COPY backend /app/backend
COPY frontend /app/frontend
COPY migrations /app/migrations
COPY database/seed_data.json /app/database/seed_data.json
COPY ai/scripts/live_inference.py ai/scripts/openhands_features.py ai/scripts/web_model_service.py ai/scripts/web_prediction.py /app/ai/scripts/
COPY deploy/gate.py deploy/wsgi.py /app/deploy/
COPY run.py /app/run.py
RUN useradd --create-home --uid 10001 isaretses
USER 10001
EXPOSE 8000
# Single process: one V2 model instance and one in-memory limiter store.
# TLS terminates on the separately configured trusted reverse proxy.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--threads", "2", "--timeout", "120", "--error-logfile", "-", "deploy.wsgi:app"]
