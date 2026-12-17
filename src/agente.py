import re

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool

from src.config import MODEL_NAME, GEMINI_API_KEY
from src.autenticacion import validar_acceso
from src.seguridad import preparar_prompt_seguro, IntentoDeInyeccionError
from src.auditoria import registrar_evento_auditoria
from src.vectorstore import indexar_corpus_si_no_existe
from src.herramientas import (
    buscar_en_documentacion_onboarding,
    consultar_directorio_empleados,
    calcular_vacaciones,
    consultar_cursos_rol
)

# 1. Aseguramos que el corpus RAG esté indexado al arrancar
vectorstore_global = indexar_corpus_si_no_existe()

# 2. Inicializamos el LLM modular
modelo = ChatGoogleGenerativeAI(model=MODEL_NAME, google_api_key=GEMINI_API_KEY)

# 3. Agrupamos las herramientas oficiales de Onby
herramientas = [
    buscar_en_documentacion_onboarding,
    consultar_directorio_empleados,
    calcular_vacaciones,
    consultar_cursos_rol
]

# Vinculamos las herramientas al modelo (Bind Tools - forma moderna y robusta en LangChain)
modelo_con_herramientas = modelo.bind_tools(herramientas)

# Fuentes oficiales de las herramientas que no consultan la base vectorial
FUENTES_POR_HERRAMIENTA = {
    "consultar_directorio_empleados": "Directorio Corporativo de Colaboradores",
    "calcular_vacaciones": "Calendario Laboral y Vacaciones",
    "consultar_cursos_rol": "Catálogo de Cursos E-learning"
}

MAX_ITERACIONES_HERRAMIENTAS = 4


def extraer_fuentes(texto_herramienta: str, herramienta: str) -> list[str]:
    """
    Obtiene los documentos citados en el resultado de una herramienta.
    Para la búsqueda RAG se leen las marcas '(Fuente: ...)' del texto recuperado;
    para las herramientas de datos se usa la fuente oficial declarada.
    """
    fuentes = []
    if herramienta == "buscar_en_documentacion_onboarding":
        for coincidencia in re.findall(r"Fuente:\s*([^)\]\n]+)", str(texto_herramienta)):
            nombre = coincidencia.strip().rstrip(".").strip()
            if nombre and nombre not in fuentes:
                fuentes.append(nombre)
    else:
        fuente_fija = FUENTES_POR_HERRAMIENTA.get(herramienta)
        if fuente_fija:
            fuentes.append(fuente_fija)
    return fuentes


def _preparar_consulta(email_colaborador: str, pregunta: str):
    """
    Valida la identidad del colaborador y la seguridad de la consulta.
    Retorna (contexto, None) si la consulta puede procesarse, o (None, resultado) si debe detenerse.
    """
    try:
        colaborador = validar_acceso(email_colaborador)
    except ValueError as e:
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario="DESCONOCIDA",
            evento="ACCESO_DENEGADO",
            pregunta=pregunta,
            estado_seguridad="RECHAZADO_AUTENTICACION",
            detalles={"error": str(e)}
        )
        return None, {
            "estado": "rechazado",
            "codigo": "ACCESO_DENEGADO",
            "trace_id": trace_id,
            "respuesta": "No pude validar tu identidad corporativa. Verifica que tu correo esté registrado en el directorio de NovaPay.",
            "fuentes": []
        }

    area = colaborador.get("area", "General")
    nombre = colaborador.get("nombre", "Colaborador")
    fecha_ingreso = colaborador.get("fecha_ingreso")

    # Validación de seguridad contra manipulación de instrucciones
    try:
        system_instruction, _, _ = preparar_prompt_seguro(
            pregunta=pregunta,
            documentos=[],
            colaborador=colaborador
        )
    except IntentoDeInyeccionError as e:
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="INTENTO_PROMPT_INJECTION",
            pregunta=pregunta,
            estado_seguridad="BLOQUEADO_SEGURIDAD",
            detalles={"motivo": str(e)}
        )
        return None, {
            "estado": "bloqueado",
            "codigo": "BLOQUEADO_SEGURIDAD",
            "trace_id": trace_id,
            "colaborador": nombre,
            "area": area,
            "respuesta": f"Hola {nombre}. Esta consulta ha sido bloqueada por nuestros protocolos de seguridad. ¿En qué más puedo ayudarte hoy?",
            "fuentes": []
        }

    return {
        "colaborador": colaborador,
        "nombre": nombre,
        "area": area,
        "fecha_ingreso": fecha_ingreso,
        "system_instruction": system_instruction
    }, None


def generar_respuesta_onby(email_colaborador: str, pregunta: str):
    """
    Genera la respuesta de Onby por partes, para mostrarla mientras se escribe.
    Eventos emitidos:
      {"tipo": "fuentes", "fuentes": [...]}  -> documentos que respaldan la respuesta
      {"tipo": "chunk", "texto": "..."}      -> fragmento de texto para la burbuja del chat
      {"tipo": "fin", "resultado": {...}}    -> resultado final con su trace_id
      {"tipo": "error", "resultado": {...}}  -> la consulta no pudo completarse
    """
    contexto, error = _preparar_consulta(email_colaborador, pregunta)
    if error:
        yield {"tipo": "error", "resultado": error}
        return

    nombre = contexto["nombre"]
    area = contexto["area"]
    fecha_ingreso = contexto["fecha_ingreso"]

    try:
        # Creamos un mapa de nombre de herramienta -> función para ejecución directa
        mapa_herramientas = {t.name: t for t in herramientas}

        # Instrucciones de citación y formato que acompañan al prompt de seguridad
        instruccion_citacion = (
            "\nREGLA ESTRICTA DE CITACIÓN: Al final de tu respuesta, DEBES incluir obligatoriamente "
            "la fuente de donde obtuviste la información, usando exactamente el nombre oficial que "
            "aparezca como 'Fuente:' en el resultado de la herramienta."
        )
        instruccion_formato = (
            "\nFORMATO DE RESPUESTA: responde en texto plano, sin markdown (nada de asteriscos, almohadillas, "
            "comillas invertidas ni tablas). Puedes usar guiones simples para enumerar y saltos de línea "
            "para separar ideas."
        )
        contexto_usuario = (
            f"\nContexto del usuario: Nombre={nombre}, Área={area}"
            + (f", Fecha de ingreso={fecha_ingreso}" if fecha_ingreso else "")
        )
        mensajes = [
            ("system", contexto["system_instruction"] + contexto_usuario + instruccion_citacion + instruccion_formato),
            ("human", pregunta)
        ]

        fuentes_detectadas = []
        fuentes_enviadas = []
        texto_acumulado = []
        iteraciones = 0
        llamadas_ejecutadas = 0

        while True:
            # Avisamos las fuentes apenas las conocemos, antes de empezar a escribir
            if fuentes_detectadas and fuentes_detectadas != fuentes_enviadas:
                fuentes_enviadas = list(fuentes_detectadas)
                yield {"tipo": "fuentes", "fuentes": fuentes_enviadas}

            respuesta_ia = None
            for fragmento in modelo_con_herramientas.stream(mensajes):
                respuesta_ia = fragmento if respuesta_ia is None else respuesta_ia + fragmento
                texto_fragmento = getattr(fragmento, "text", "") or ""
                if texto_fragmento:
                    texto_acumulado.append(texto_fragmento)
                    yield {"tipo": "chunk", "texto": texto_fragmento}

            # Si el modelo no pidió herramientas (o ya agotamos el máximo), la respuesta está completa
            if (
                respuesta_ia is None
                or not respuesta_ia.tool_calls
                or iteraciones >= MAX_ITERACIONES_HERRAMIENTAS
            ):
                break

            iteraciones += 1
            mensajes.append(respuesta_ia)

            for llamada in respuesta_ia.tool_calls:
                nombre_tool = llamada["name"]
                args_tool = dict(llamada.get("args") or {})
                llamadas_ejecutadas += 1

                # Ajuste automático de parámetros según la herramienta
                if nombre_tool == "buscar_en_documentacion_onboarding" and not args_tool.get("area_usuario"):
                    args_tool["area_usuario"] = area
                if nombre_tool == "calcular_vacaciones" and not args_tool.get("fecha_ingreso_str") and fecha_ingreso:
                    args_tool["fecha_ingreso_str"] = fecha_ingreso
                if nombre_tool == "consultar_cursos_rol" and not args_tool.get("area"):
                    args_tool["area"] = area

                print(f"\n[Agent Tool Call detected]: {nombre_tool} con argumentos {args_tool}")

                tool_func = mapa_herramientas.get(nombre_tool)
                try:
                    resultado_tool = tool_func.invoke(args_tool) if tool_func else "Herramienta no encontrada."
                except Exception as error_tool:
                    resultado_tool = f"No fue posible ejecutar la herramienta: {error_tool}"

                # Registramos las fuentes que respaldan esta parte de la respuesta
                for fuente in extraer_fuentes(resultado_tool, nombre_tool):
                    if fuente not in fuentes_detectadas:
                        fuentes_detectadas.append(fuente)

                # En las herramientas de datos añadimos la fuente oficial para que el modelo la cite igual
                if nombre_tool in FUENTES_POR_HERRAMIENTA:
                    resultado_tool = f"{resultado_tool}\n\n(Fuente: {FUENTES_POR_HERRAMIENTA[nombre_tool]})"

                mensajes.append(ToolMessage(content=str(resultado_tool), tool_call_id=llamada["id"]))

            # Instrucción de apoyo para asegurar que la respuesta final incluya la fuente
            mensajes.append(("human", "Por favor redacta la respuesta final basada en el resultado de la herramienta anterior, asegurándote de incluir explícitamente la fuente o documento de referencia utilizado."))

        respuesta_texto = "".join(texto_acumulado).strip()
        if not respuesta_texto:
            respuesta_texto = (
                "No pude completar la respuesta con la información disponible en la documentación oficial. "
                "¿Puedes reformular tu consulta con un poco más de detalle?"
            )

        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="CONSULTA_EXITOSA",
            pregunta=pregunta,
            estado_seguridad="APROBADO",
            detalles={
                "tipo_ejecucion": "Gemini Tool Binding Directo (streaming)",
                "herramientas_ejecutadas": llamadas_ejecutadas,
                "fuentes": fuentes_detectadas
            }
        )

        yield {"tipo": "fin", "resultado": {
            "estado": "exito",
            "codigo": None,
            "trace_id": trace_id,
            "colaborador": nombre,
            "area": area,
            "respuesta": respuesta_texto,
            "fuentes": fuentes_detectadas
        }}

    except Exception as e:
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="ERROR_AGENTE",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={"error": str(e)}
        )
        yield {"tipo": "error", "resultado": {
            "estado": "error",
            "codigo": "ERROR_INTERNO",
            "trace_id": trace_id,
            "colaborador": nombre,
            "area": area,
            "respuesta": "Ocurrió un problema técnico al procesar tu consulta. Por favor inténtalo nuevamente en unos segundos.",
            "fuentes": []
        }}


def consultar_asistente_onby(email_colaborador: str, pregunta: str) -> dict:
    """
    Versión sin streaming: consume los eventos generados y devuelve el resultado completo.
    Mantiene el mismo contrato que usan la API y los ejemplos del proyecto.
    """
    resultado = None
    for evento in generar_respuesta_onby(email_colaborador, pregunta):
        if evento["tipo"] in ("fin", "error"):
            resultado = evento["resultado"]

    if resultado is None:
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario="DESCONOCIDA",
            evento="ERROR_AGENTE",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={"error": "La consulta terminó sin entregar resultado"}
        )
        return {
            "estado": "error",
            "codigo": "ERROR_INTERNO",
            "trace_id": trace_id,
            "respuesta": "Ocurrió un problema técnico al procesar tu consulta. Por favor inténtalo nuevamente en unos segundos.",
            "fuentes": []
        }

    return resultado

if __name__ == "__main__":
    print("Probando Agente Onby con Tool Binding...")
    res = consultar_asistente_onby(
        email_colaborador="mauricio.cabellos@novapay.cl",
        pregunta="¿Quién es el VP de Ingeniería y a quién reporta?"
    )
    print("\nRespuesta Final:", res.get("respuesta"))
