from datetime import datetime, timedelta

import pytest
from langchain_core.documents import Document

import src.herramientas as herramientas


class RetrieverFalso:
    """Sustituye al retriever real para no depender de embeddings ni de la red."""

    def __init__(self, documentos):
        self.documentos = documentos
        self.consultas = []

    def invoke(self, consulta):
        self.consultas.append(consulta)
        return self.documentos


def test_busqueda_en_documentacion_incluye_la_fuente(monkeypatch):
    retriever = RetrieverFalso([
        Document(page_content="Te corresponden 15 días hábiles al año.", metadata={"source": "Calendario Laboral y Vacaciones"}),
        Document(page_content="Se solicitan con 15 días de anticipación.", metadata={"source": "Calendario Laboral y Vacaciones"}),
    ])
    monkeypatch.setattr(herramientas, "obtener_retriever_con_filtro", lambda area_colaborador, k=3: retriever)

    resultado = herramientas.buscar_en_documentacion_onboarding.invoke(
        {"consulta": "días de vacaciones", "area_usuario": "TI"}
    )

    assert "15 días hábiles" in resultado
    assert "Fuente: Calendario Laboral y Vacaciones" in resultado
    assert retriever.consultas == ["días de vacaciones"]


def test_busqueda_en_documentacion_sin_resultados(monkeypatch):
    monkeypatch.setattr(
        herramientas, "obtener_retriever_con_filtro", lambda area_colaborador, k=3: RetrieverFalso([])
    )

    resultado = herramientas.buscar_en_documentacion_onboarding.invoke(
        {"consulta": "tema inexistente", "area_usuario": "TI"}
    )

    assert "No se encontró información" in resultado


def test_directorio_encuentra_colaborador_con_su_jefatura():
    resultado = herramientas.consultar_directorio_empleados.invoke({"nombre_o_correo": "Daniela Osorio"})

    assert "Daniela Osorio" in resultado
    assert "Reporta a" in resultado
    assert "@novapay.cl" in resultado


def test_directorio_sin_coincidencias():
    resultado = herramientas.consultar_directorio_empleados.invoke({"nombre_o_correo": "Persona Inexistente XYZ"})

    assert "No se encontraron colaboradores" in resultado


def test_vacaciones_colaborador_con_antiguedad_suficiente():
    fecha = (datetime.now() - timedelta(days=400)).strftime("%Y-%m-%d")

    resultado = herramientas.calcular_vacaciones.invoke({"fecha_ingreso_str": fecha})

    assert "Días hábiles acumulados estimados" in resultado
    assert "Cumples con el período mínimo de 6 meses" in resultado


def test_vacaciones_colaborador_nuevo_no_es_elegible():
    fecha = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    resultado = herramientas.calcular_vacaciones.invoke({"fecha_ingreso_str": fecha})

    assert "Aún no cumples con el período mínimo de 6 meses" in resultado


def test_vacaciones_con_formato_de_fecha_invalido():
    resultado = herramientas.calcular_vacaciones.invoke({"fecha_ingreso_str": "15-01-2026"})

    assert "Formato de fecha inválido" in resultado


@pytest.mark.parametrize(
    "area,texto_esperado",
    [
        ("TI", "Git Flow"),
        ("Ventas", "CRM NovaPay"),
        ("Marketing", "Tone of Voice"),
    ],
)
def test_cursos_por_area(area, texto_esperado):
    resultado = herramientas.consultar_cursos_rol.invoke({"area": area})

    assert texto_esperado in resultado


def test_cursos_de_area_desconocida_entrega_los_generales():
    resultado = herramientas.consultar_cursos_rol.invoke({"area": "Logística"})

    assert "Cursos Obligatorios Generales" in resultado
