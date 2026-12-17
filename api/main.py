"""
Entrada alternativa para levantar la API: uvicorn api.main:app o python3 -m api.main.

La aplicación está definida en src/main.py; aquí solo se reexporta.
"""

import os

import uvicorn

from src.main import app, cargar_agente  # noqa: F401

cargar_agente()


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=False,
    )
