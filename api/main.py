"""
Punto de entrada de la API FastAPI de Onby (Requisito R7).

La implementación completa de la aplicación vive en `src/main.py`; este módulo
la reexporta para que el servicio pueda levantarse también como `api.main:app`:

    uvicorn api.main:app --host 0.0.0.0 --port 8000

o directamente:

    python3 -m api.main
"""

import os

import uvicorn

from src.main import app, cargar_agente  # noqa: F401

# Asegura que el agente (y la indexación del corpus si está vacío) se cargue al arrancar.
cargar_agente()


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=False,
    )
