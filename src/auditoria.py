import os
import json
import logging
from logging.handlers import RotatingFileHandler
import uuid
from datetime import datetime, timezone

from src.seguridad import redactar_datos_sensibles

# Configuración del directorio de logs
LOGS_DIR = "logs"
if not os.path.exists(LOGS_DIR):
    os.makedirs(LOGS_DIR)

AUDIT_LOG_FILE = os.path.join(LOGS_DIR, "onboarding_audit.jsonl")

class JsonFormatter(logging.Formatter):
    """Formateador personalizado para convertir registros de auditoría en JSON estructurado de una línea."""
    def format(self, record):
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "level": record.levelname,
            "evento": record.getMessage(),
        }
        if hasattr(record, "extra_data"):
            payload.update(record.extra_data)
        return json.dumps(payload, ensure_ascii=False)

# Configuración del logger de auditoría corporativa
logger = logging.getLogger("novapay_audit")
logger.setLevel(logging.INFO)

# Stream handler para consola
console_handler = logging.StreamHandler()
console_handler.setFormatter(JsonFormatter())

# File handler rotativo para persistencia (máx 5MB por archivo, guarda hasta 3 respaldos)
file_handler = RotatingFileHandler(
    AUDIT_LOG_FILE,
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8"
)
file_handler.setFormatter(JsonFormatter())

if not logger.handlers:
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

logger.propagate = False

def generar_trace_id() -> str:
    """Genera un identificador de traza con formato corporativo (trace-<10 hex>)."""
    return f"trace-{uuid.uuid4().hex[:10]}"


def registrar_evento_auditoria(
    email_usuario: str,
    area_usuario: str,
    evento: str,
    pregunta: str = None,
    estado_seguridad: str = "APROBADO",
    detalles: dict = None
):
    """
    Registra un evento de auditoría estructurado asociado a un usuario y su interacción con el asistente Onby.
    """
    trace_id = generar_trace_id()
    
    extra_data = {
        "trace_id": trace_id,
        "usuario_email": email_usuario,
        "usuario_area": area_usuario,
        "estado_seguridad": estado_seguridad,
    }

    if pregunta:
        extra_data["pregunta"] = redactar_datos_sensibles(pregunta)

    if detalles:
        for clave, valor in detalles.items():
            extra_data[clave] = redactar_datos_sensibles(valor) if isinstance(valor, str) else valor

    logger.info(evento, extra={"extra_data": extra_data})
    return trace_id
