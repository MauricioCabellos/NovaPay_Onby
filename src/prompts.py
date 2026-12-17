"""
Plantillas de prompt de Onby.

El mensaje de sistema lleva la personalidad, las reglas de seguridad, las
instrucciones de citación y el formato de salida. El mensaje humano lleva el
contexto delimitado entre <contexto> y </contexto>, los datos del colaborador y
la pregunta.
"""

from langchain_core.prompts import ChatPromptTemplate

from src.seguridad import PROMPT_SYSTEM, PLANTILLA_USUARIO

INSTRUCCION_CITACION = (
    "\nREGLA ESTRICTA DE CITACIÓN: Al final de tu respuesta, DEBES incluir obligatoriamente "
    "la fuente de donde obtuviste la información, usando exactamente el nombre oficial que "
    "aparezca como 'Fuente:' en el resultado de la herramienta."
)

INSTRUCCION_FORMATO = (
    "\nFORMATO DE RESPUESTA: responde en texto plano, sin markdown (nada de asteriscos, almohadillas, "
    "comillas invertidas ni tablas). Puedes usar guiones simples para enumerar y saltos de línea "
    "para separar ideas."
)

PLANTILLA_SISTEMA_ONBY = (
    PROMPT_SYSTEM
    + "\n\nContexto del usuario: Nombre={nombre}, Área={area}, Fecha de ingreso={fecha_ingreso}."
    + INSTRUCCION_CITACION
    + INSTRUCCION_FORMATO
)

PLANTILLA_HUMANA_ONBY = PLANTILLA_USUARIO

CONTEXTO_VACIO = (
    "Aún no hay documentos recuperados. Si la pregunta requiere información oficial, "
    "usa tus herramientas; sus resultados llegarán delimitados entre <contexto> y </contexto>."
)


def crear_prompt_onby() -> ChatPromptTemplate:
    return ChatPromptTemplate.from_messages([
        ("system", PLANTILLA_SISTEMA_ONBY),
        ("human", PLANTILLA_HUMANA_ONBY),
    ])


def construir_mensajes_iniciales(pregunta: str, colaborador: dict, contexto: str = "") -> list:
    prompt = crear_prompt_onby()
    return prompt.format_messages(
        nombre=colaborador.get("nombre", "Colaborador"),
        area=colaborador.get("area", "General"),
        cargo=colaborador.get("cargo", "Nuevo Colaborador"),
        fecha_ingreso=colaborador.get("fecha_ingreso") or "No informada",
        contexto=contexto or CONTEXTO_VACIO,
        pregunta=pregunta,
    )
