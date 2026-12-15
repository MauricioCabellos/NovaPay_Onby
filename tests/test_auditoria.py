import json
import os
import re

from src.auditoria import registrar_evento_auditoria

CORREO = "mauricio.cabellos@novapay.cl"


def test_evento_tiene_estructura_completa(eventos_auditoria):
    trace_id = registrar_evento_auditoria(
        email_usuario=CORREO,
        area_usuario="TI",
        evento="CONSULTA_EXITOSA",
        pregunta="¿Cuántos días de vacaciones tengo?",
        estado_seguridad="APROBADO",
        detalles={"fuentes": ["Calendario Laboral y Vacaciones"]},
    )

    evento = eventos_auditoria()[-1]

    assert evento["trace_id"] == trace_id
    assert evento["evento"] == "CONSULTA_EXITOSA"
    assert evento["usuario_email"] == CORREO
    assert evento["usuario_area"] == "TI"
    assert evento["estado_seguridad"] == "APROBADO"
    assert evento["level"] == "INFO"
    assert re.match(r"^\d{4}-\d{2}-\d{2}T", evento["timestamp"])


def test_trace_id_tiene_formato_corporativo(eventos_auditoria):
    trace_id = registrar_evento_auditoria(CORREO, "TI", "PRUEBA_DE_TRAZA")

    assert re.match(r"^trace-[0-9a-f]{10}$", trace_id)


def test_auditoria_es_por_usuario(eventos_auditoria):
    registrar_evento_auditoria("valentina.munoz@novapay.cl", "Marketing", "CONSULTA_EXITOSA")
    registrar_evento_auditoria(CORREO, "TI", "CONSULTA_EXITOSA")

    eventos = eventos_auditoria()[-2:]

    assert eventos[0]["usuario_email"] == "valentina.munoz@novapay.cl"
    assert eventos[0]["usuario_area"] == "Marketing"
    assert eventos[1]["usuario_email"] == CORREO
    assert eventos[1]["usuario_area"] == "TI"


def test_la_pregunta_se_guarda_sin_datos_personales(eventos_auditoria):
    registrar_evento_auditoria(
        CORREO,
        "TI",
        "CONSULTA_EXITOSA",
        pregunta="Mi RUT es 12.345.678-9 y mi correo personal es juan.perez@correo.cl",
    )

    evento = eventos_auditoria()[-1]

    assert "12.345.678-9" not in evento["pregunta"]
    assert "juan.perez@correo.cl" not in evento["pregunta"]
    assert "[RUT_REDACTADO]" in evento["pregunta"]
    assert "[CORREO_REDACTADO]" in evento["pregunta"]


def test_los_detalles_tambien_se_redactan(eventos_auditoria):
    registrar_evento_auditoria(
        CORREO,
        "TI",
        "ERROR_AGENTE",
        detalles={"error": "fallo al contactar +56912345678", "codigo": 500},
    )

    evento = eventos_auditoria()[-1]

    assert evento["error"] == "fallo al contactar [TELEFONO_REDACTADO]"
    assert evento["codigo"] == 500


def test_las_fuentes_se_guardan_como_lista(eventos_auditoria):
    registrar_evento_auditoria(
        CORREO, "TI", "CONSULTA_EXITOSA", detalles={"fuentes": ["Calendario Laboral y Vacaciones"]}
    )

    evento = eventos_auditoria()[-1]

    assert evento["fuentes"] == ["Calendario Laboral y Vacaciones"]


def test_los_logs_no_contienen_la_clave_de_api(archivo_auditoria_temporal):
    registrar_evento_auditoria(CORREO, "TI", "CONSULTA_EXITOSA", pregunta="Consulta de prueba")
    clave = os.getenv("GEMINI_API_KEY") or ""

    contenido = archivo_auditoria_temporal.read_text(encoding="utf-8")

    assert clave not in contenido
    for linea in contenido.splitlines():
        json.loads(linea)  # cada línea debe ser JSON válido
