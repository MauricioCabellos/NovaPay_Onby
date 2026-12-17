# Imagen de Onby: API FastAPI + interfaz web estática en un solo contenedor.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Herramientas de compilación por si alguna dependencia no trae binario precompilado.
# Se eliminan en la misma capa para no inflar la imagen final.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

# Código, corpus de conocimiento e interfaz web
COPY src ./src
COPY data ./data
COPY frontend ./frontend

# Carpetas persistentes y usuario sin privilegios
RUN mkdir -p /app/chroma_db /app/logs \
    && useradd --create-home --shell /bin/bash onby \
    && chown -R onby:onby /app

USER onby

ENV HOME=/home/onby \
    CHROMA_DB_DIR=/app/chroma_db \
    API_HOST=0.0.0.0 \
    API_PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=300s --retries=3 \
    CMD python -c "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
