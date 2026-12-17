"""
API de Onby — Asistente de Onboarding de NovaPay.

Expone el agente de onboarding al frontend web mediante dos endpoints:

- POST /api/auth  : valida el correo corporativo y devuelve el perfil del colaborador.
- POST /api/chat  : recibe una pregunta, la procesa con el agente y devuelve
                    la respuesta junto a sus fuentes citadas y un trace_id de auditoría.

El diseño prioriza que ninguna excepción llegue sin control al cliente: todas las
respuestas mantienen la misma forma (estado, respuesta, fuentes, trace_id).
"""

import json
import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.autenticacion import autenticar_colaborador
from src.auditoria import registrar_evento_auditoria

logger = logging.getLogger("novapay_api")

DOMINIO_CORPORATIVO = "novapay.cl"

# Orígenes autorizados a consumir la API (frontend local y contenedor de Docker)
ORIGENES_PERMITIDOS = [
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "null",  # necesario cuando index.html se abre directamente como archivo local
]

# El agente se carga de forma diferida para que la API pueda levantar y responder
# /api/health incluso si la indexación del corpus aún está en curso o falla.
_agente = None


def cargar_agente():
    """Importa el módulo del agente una sola vez (la primera importación indexa el corpus)."""
    global _agente
    if _agente is None:
        from src import agente as modulo_agente
        _agente = modulo_agente
    return _agente


def agente_disponible() -> bool:
    """Indica si el agente ya está cargado sin forzar su inicialización."""
    return _agente is not None


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    """Precarga el agente al arrancar para que la primera consulta no pague la indexación."""
    try:
        cargar_agente()
        logger.info("Agente Onby cargado y listo para recibir consultas.")
    except Exception as error:  # pragma: no cover - depende del entorno
        logger.error("No fue posible precargar el agente: %s", error)
    yield


app = FastAPI(
    title="Onby — Asistente de Onboarding NovaPay",
    description="API del asistente corporativo de onboarding con RAG, herramientas y auditoría.",
    version="1.0.0",
    lifespan=ciclo_de_vida,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES_PERMITIDOS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


# ==========================================
# Modelos de entrada
# ==========================================
class SolicitudAutenticacion(BaseModel):
    email: str = Field(..., min_length=3, max_length=200, description="Correo corporativo del colaborador")


class SolicitudConsulta(BaseModel):
    email: str = Field(..., min_length=3, max_length=200, description="Correo corporativo del colaborador")
    pregunta: str = Field(..., min_length=1, max_length=2000, description="Consulta del colaborador para Onby")


def normalizar_email(email: str) -> str:
    return (email or "").strip().lower()


def es_correo_corporativo(email: str) -> bool:
    if email.count("@") != 1:
        return False
    usuario, dominio = email.split("@")
    return bool(usuario) and dominio == DOMINIO_CORPORATIVO


def normalizar_solicitud_chat(solicitud: SolicitudConsulta) -> tuple[str, str]:
    """Valida la forma de la consulta y devuelve (email, pregunta) ya normalizados."""
    email = normalizar_email(solicitud.email)
    pregunta = (solicitud.pregunta or "").strip()

    if not es_correo_corporativo(email):
        raise HTTPException(
            status_code=400,
            detail=f"Debes ingresar un correo corporativo terminado en @{DOMINIO_CORPORATIVO}.",
        )

    if not pregunta:
        raise HTTPException(status_code=400, detail="La pregunta no puede estar vacía.")

    return email, pregunta


# ==========================================
# Endpoints
# ==========================================
@app.get("/api", tags=["Salud"])
def inicio():
    """Descripción de la API (útil para comprobar que el servicio está arriba)."""
    return {
        "servicio": "Onby — Asistente de Onboarding NovaPay",
        "estado": "operativo",
        "documentacion": "/docs",
        "endpoints": ["/api/health", "/api/auth", "/api/chat", "/api/chat/stream"],
    }


@app.get("/api/health", tags=["Salud"])
def estado_servicio():
    """Verificación de disponibilidad usada por Docker y por el frontend."""
    return {
        "estado": "ok",
        "agente_listo": agente_disponible(),
        "modelo": os.getenv("MODEL_NAME", "gemini-3.5-flash-lite"),
    }


@app.get("/health", include_in_schema=False)
def estado_servicio_alias():
    """Alias corto de /api/health para monitores y balanceadores de carga."""
    return estado_servicio()


@app.post("/api/auth", tags=["Autenticación"])
def autenticar(solicitud: SolicitudAutenticacion):
    """
    Valida que el correo pertenezca al dominio corporativo y exista en el directorio.
    Devuelve el perfil mínimo necesario para personalizar el chat.
    """
    email = normalizar_email(solicitud.email)

    if not es_correo_corporativo(email):
        raise HTTPException(
            status_code=400,
            detail=f"Debes ingresar un correo corporativo terminado en @{DOMINIO_CORPORATIVO}.",
        )

    try:
        colaborador = autenticar_colaborador(email)
    except Exception as error:
        logger.error("Fallo al leer el directorio de colaboradores: %s", error)
        raise HTTPException(
            status_code=503,
            detail="El directorio de colaboradores no está disponible en este momento.",
        )

    if not colaborador:
        registrar_evento_auditoria(
            email_usuario=email,
            area_usuario="DESCONOCIDA",
            evento="ACCESO_DENEGADO",
            estado_seguridad="RECHAZADO_AUTENTICACION",
            detalles={"motivo": "correo_no_registrado", "origen": "api_auth"},
        )
        raise HTTPException(
            status_code=401,
            detail="El correo no está registrado en el directorio de NovaPay.",
        )

    area = colaborador.get("area", "General")
    registrar_evento_auditoria(
        email_usuario=email,
        area_usuario=area,
        evento="AUTENTICACION_EXITOSA",
        estado_seguridad="APROBADO",
        detalles={"origen": "api_auth"},
    )

    return {
        "email": email,
        "nombre": colaborador.get("nombre", "Colaborador"),
        "area": area,
        "cargo": colaborador.get("cargo"),
    }


@app.post("/api/chat", tags=["Asistente"])
def conversar(solicitud: SolicitudConsulta):
    """
    Procesa una consulta del colaborador con el agente Onby.
    Nunca lanza excepciones sin control: siempre devuelve estado, respuesta, fuentes y trace_id.
    """
    email, pregunta = normalizar_solicitud_chat(solicitud)

    try:
        agente = cargar_agente()
        resultado = agente.consultar_asistente_onby(email, pregunta)
    except Exception as error:
        trace_id = registrar_evento_auditoria(
            email_usuario=email,
            area_usuario="DESCONOCIDA",
            evento="ERROR_NO_CONTROLADO",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={"error": str(error), "origen": "api_chat"},
        )
        logger.exception("Error no controlado al procesar la consulta")
        return JSONResponse(
            status_code=500,
            content={
                "estado": "error",
                "codigo": "ERROR_INTERNO",
                "trace_id": trace_id,
                "respuesta": "Ocurrió un problema técnico al procesar tu consulta. Por favor inténtalo nuevamente en unos segundos.",
                "fuentes": [],
            },
        )

    estado = resultado.get("estado", "error")
    cuerpo = {
        "estado": estado,
        "codigo": resultado.get("codigo"),
        "trace_id": resultado.get("trace_id"),
        "respuesta": resultado.get("respuesta", ""),
        "fuentes": resultado.get("fuentes", []),
        "colaborador": resultado.get("colaborador"),
        "area": resultado.get("area"),
    }

    if estado == "rechazado":
        return JSONResponse(status_code=401, content=cuerpo)
    if estado == "error":
        return JSONResponse(status_code=500, content=cuerpo)
    return cuerpo


@app.post("/api/chat/stream", tags=["Asistente"])
def conversar_stream(solicitud: SolicitudConsulta):
    """
    Igual que /api/chat, pero entrega la respuesta por partes usando Server-Sent Events.
    Formato de cada mensaje:  data: {"tipo": "chunk" | "fuentes" | "fin" | "error", ...}
    """
    email, pregunta = normalizar_solicitud_chat(solicitud)

    def eventos():
        try:
            agente = cargar_agente()
            for evento in agente.generar_respuesta_onby(email, pregunta):
                yield f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"
        except Exception as error:
            # Red de seguridad: incluso si falla la generación, el cliente recibe un cierre válido
            trace_id = registrar_evento_auditoria(
                email_usuario=email,
                area_usuario="DESCONOCIDA",
                evento="ERROR_NO_CONTROLADO",
                pregunta=pregunta,
                estado_seguridad="ERROR",
                detalles={"error": str(error), "origen": "api_chat_stream"},
            )
            logger.exception("Error no controlado durante el streaming de la respuesta")
            payload = {
                "tipo": "error",
                "resultado": {
                    "estado": "error",
                    "codigo": "ERROR_INTERNO",
                    "trace_id": trace_id,
                    "respuesta": "Ocurrió un problema técnico al procesar tu consulta. Por favor inténtalo nuevamente en unos segundos.",
                    "fuentes": [],
                },
            }
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        eventos(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ==========================================
# Interfaz web (frontend estático)
# ==========================================
# Se sirve al final para no tapar las rutas /api y /docs. Así un solo contenedor
# atiende la página y la API en el mismo origen (sin problemas de CORS).
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", "8000")),
        reload=False,
    )
