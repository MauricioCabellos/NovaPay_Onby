"""
Plantillas de prompt de Onby (Requisito R4).

Usa ChatPromptTemplate de LangChain con dos mensajes separados por rol:

- system: personalidad, reglas de seguridad, contexto del colaborador, regla de
  citación de fuentes y formato de respuesta en texto plano.
- human: plantilla que delimita el contexto recuperado entre etiquetas
  <contexto> y </contexto>, incluye los datos del colaborador y la pregunta.

El contexto recuperado por las herramientas también se entrega al modelo dentro
de etiquetas <contexto>...</contexto> (ver src/agente.py), de modo que la
delimitación estructural (Capa 2 de seguridad) se mantiene durante todo el flujo.
"""

from langchain_core.prompts import ChatPromptTemplate

from src.seguridad import PROMPT_SYSTEM, PLANTILLA_USUARIO

# Instrucciones que se agregan al mensaje de sistema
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

# Mensaje de sistema: rol + contexto del colaborador + reglas de salida
PLANTILLA_SISTEMA_ONBY = (
    PROMPT_SYSTEM
    + "\n\nContexto del usuario: Nombre={nombre}, Área={area}, Fecha de ingreso={fecha_ingreso}."
    + INSTRUCCION_CITACION
    + INSTRUCCION_FORMATO
)

# Mensaje humano: contexto delimitado + datos del colaborador + pregunta
PLANTILLA_HUMANA_ONBY = PLANTILLA_USUARIO

CONTEXTO_VACIO = (
    "Aún no hay documentos recuperados. Si la pregunta requiere información oficial, "
    "usa tus herramientas; sus resultados llegarán delimitados entre <contexto> y </contexto>."
)


def crear_prompt_onby() -> ChatPromptTemplate:
    """Crea la plantilla de chat de Onby con los mensajes system y human separados."""
    return ChatPromptTemplate.from_messages([
        ("system", PLANTILLA_SISTEMA_ONBY),
        ("human", PLANTILLA_HUMANA_ONBY),
    ])


def construir_mensajes_iniciales(pregunta: str, colaborador: dict, contexto: str = "") -> list:
    """
    Formatea la plantilla de Onby y devuelve la lista de mensajes iniciales
    [SystemMessage, HumanMessage] lista para enviarse al modelo.
    """
    prompt = crear_prompt_onby()
    return prompt.format_messages(
        nombre=colaborador.get("nombre", "Colaborador"),
        area=colaborador.get("area", "General"),
        cargo=colaborador.get("cargo", "Nuevo Colaborador"),
        fecha_ingreso=colaborador.get("fecha_ingreso") or "No informada",
        contexto=contexto or CONTEXTO_VACIO,
        pregunta=pregunta,
    )
