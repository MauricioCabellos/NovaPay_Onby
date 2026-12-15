import pytest

from src.pipeline_texto import (
    cargar_y_procesar_corpus,
    determinar_area_por_archivo,
    obtener_nombre_amigable_fuente,
)

NOMBRES_ESPERADOS = {
    "00-INDEX.md": "Índice General de Manuales de Onboarding",
    "01-empresa.md": "Manual General de Empresa",
    "02-onboarding-guias.md": "Guías de Onboarding por Rol",
    "03-cursos-elearning.md": "Catálogo de Cursos E-learning",
    "04-beneficios.md": "Documento de Beneficios y Compensaciones",
    "05-calendario-laboral.md": "Calendario Laboral y Vacaciones",
    "06-software-politica.md": "Política de Software y TI",
    "07-legal-cumplimiento.md": "Normativa Legal y Cumplimiento",
    "08-gestion-problemas.md": "Protocolo de Gestión de Problemas",
    "09-recursos-internos.md": "Recursos Internos y Canales de Soporte",
}


@pytest.mark.parametrize("archivo,esperado", NOMBRES_ESPERADOS.items())
def test_nombres_amigables_de_cada_manual(archivo, esperado):
    assert obtener_nombre_amigable_fuente(archivo) == esperado


def test_archivo_desconocido_usa_nombre_generico():
    assert obtener_nombre_amigable_fuente("archivo-inexistente.md") == "Documentación Oficial NovaPay"


def test_politica_de_software_pertenece_al_area_ti():
    assert determinar_area_por_archivo("06-software-politica.md") == "TI"
    assert determinar_area_por_archivo("05-calendario-laboral.md") == "General"


def test_corpus_genera_fragmentos_con_metadatos():
    fragmentos = cargar_y_procesar_corpus()

    assert len(fragmentos) > 100
    for fragmento in fragmentos[:50]:
        assert fragmento["page_content"].strip()
        assert set(fragmento["metadata"]) == {"source", "area", "chunk_index"}


def test_cada_fragmento_cita_un_documento_real():
    """Regresión: todas las citas decían "Documentación Oficial NovaPay" por un mapa desactualizado."""
    fragmentos = cargar_y_procesar_corpus()
    fuentes = {f["metadata"]["source"] for f in fragmentos}

    assert "Documentación Oficial NovaPay" not in fuentes
    assert len(fuentes) >= 10
