# Backend FastAPI para Railway (dos servicios: raiz del servicio = backend/)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# psycopg[binary] trae su propio libpq y oracledb usa modo thin: no se requiere
# el cliente de Oracle ni libpq del sistema. Se instalan wheels manylinux.
COPY . .
RUN pip install --upgrade pip && pip install .

# Railway inyecta PORT en tiempo de ejecucion.
ENV PORT=8000
EXPOSE 8000

# Aplica migraciones (no-op si la BD restaurada ya esta en head) y arranca la API.
# --proxy-headers / --forwarded-allow-ips: honra X-Forwarded-Proto del proxy de Railway
# para que enforce_https y la IP del cliente funcionen correctamente.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=*"]
