import json
import logging
import os
from pathlib import Path

import pytest

# Las rutas del proyecto son relativas a la raíz del repositorio
os.chdir(Path(__file__).resolve().parent.parent)

# Clave ficticia: las pruebas nunca llaman al modelo real ni generan embeddings.
os.environ.setdefault("GEMINI_API_KEY", "clave-de-prueba-para-tests")

# El agente indexa el corpus al importarse; aquí lo evitamos para que las pruebas
# sean rápidas, deterministas y no consuman cuota de la API.
import src.vectorstore as vectorstore  # noqa: E402

_INDEXAR_CORPUS_REAL = vectorstore.indexar_corpus_si_no_existe
vectorstore.indexar_corpus_si_no_existe = lambda: None


@pytest.fixture
def indexador_real(monkeypatch):
    """Restaura el indexador real para las pruebas de idempotencia (con Chroma simulado)."""
    monkeypatch.setattr(vectorstore, "indexar_corpus_si_no_existe", _INDEXAR_CORPUS_REAL)
    return _INDEXAR_CORPUS_REAL


@pytest.fixture(scope="session", autouse=True)
def archivo_auditoria_temporal(tmp_path_factory):
    """
    Redirige los registros de auditoría a un archivo temporal para no mezclar
    las pruebas con el log real del proyecto.
    """
    from src import auditoria

    ruta = tmp_path_factory.mktemp("auditoria") / "eventos.jsonl"

    for handler in list(auditoria.logger.handlers):
        auditoria.logger.removeHandler(handler)

    handler = logging.FileHandler(ruta, encoding="utf-8")
    handler.setFormatter(auditoria.JsonFormatter())
    auditoria.logger.addHandler(handler)
    auditoria.logger.setLevel(logging.INFO)

    yield ruta

    auditoria.logger.removeHandler(handler)
    handler.close()


@pytest.fixture
def eventos_auditoria(archivo_auditoria_temporal):
    """Devuelve los eventos de auditoría escritos hasta el momento."""

    def _leer():
        if not archivo_auditoria_temporal.exists():
            return []
        contenido = archivo_auditoria_temporal.read_text(encoding="utf-8").strip()
        return [json.loads(linea) for linea in contenido.splitlines() if linea.strip()]

    return _leer


@pytest.fixture
def colaborador_prueba():
    """Colaborador del área TI usado como usuario autenticado en las pruebas."""
    return {
        "email": "mauricio.cabellos@novapay.cl",
        "nombre": "Mauricio Cabellos",
        "area": "TI",
        "cargo": "Developer Fullstack (Evaluación)",
        "reporta_a": "Daniela Osorio",
        "fecha_ingreso": "2026-01-15",
        "tipo_contrato": "Indefinido",
    }
