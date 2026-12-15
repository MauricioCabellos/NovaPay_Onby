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


def consultar_asistente_onby(email_colaborador: str, pregunta: str) -> dict:
    """
    Orquestador principal del asistente Onby utilizando Tool Binding directo con Gemini.
    Flujo:
    1. Autenticación y obtención de perfil del colaborador.
    2. Validación de seguridad contra Prompt Injection.
    3. Invocación al LLM con herramientas habilitadas.
    4. Ejecución manual de la herramienta solicitada por el LLM (si aplica) y segunda vuelta.
    5. Auditoría y logging de la interacción.
    """
    # 1. Autenticación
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
        return {
            "estado": "rechazado",
            "codigo": "ACCESO_DENEGADO",
            "trace_id": trace_id,
            "respuesta": "No pude validar tu identidad corporativa. Verifica que tu correo esté registrado en el directorio de NovaPay.",
            "fuentes": []
        }

    area = colaborador.get("area", "General")
    nombre = colaborador.get("nombre", "Colaborador")
    fecha_ingreso = colaborador.get("fecha_ingreso")

    # 2. Validación de Seguridad
    try:
        system_instruction, prompt_usuario, descartados = preparar_prompt_seguro(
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
        return {
            "estado": "bloqueado",
            "codigo": "BLOQUEADO_SEGURIDAD",
            "trace_id": trace_id,
            "colaborador": nombre,
            "area": area,
            "respuesta": f"Hola {nombre}. Esta consulta ha sido bloqueada por nuestros protocolos de seguridad. ¿En qué más puedo ayudarte hoy?",
            "fuentes": []
        }

    # 3. Invocación al LLM con herramientas (bucle acotado de ejecución)
    try:
        # Creamos un mapa de nombre de herramienta -> función para ejecución directa
        mapa_herramientas = {t.name: t for t in herramientas}

        # Mensaje con system instruction y regla estricta de citación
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
            ("system", system_instruction + contexto_usuario + instruccion_citacion + instruccion_formato),
            ("human", pregunta)
        ]

        fuentes_detectadas = []
        respuesta_ia = modelo_con_herramientas.invoke(mensajes)
        iteraciones = 0
        llamadas_ejecutadas = 0

        # El modelo puede necesitar más de una herramienta para una misma pregunta,
        # por eso repetimos el ciclo mientras las solicite (con un máximo de seguridad).
        while respuesta_ia.tool_calls and iteraciones < MAX_ITERACIONES_HERRAMIENTAS:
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

            # Forzamos una instrucción de apoyo para garantizar que incluya la fuente devuelta por la herramienta
            mensajes.append(("human", "Por favor redacta la respuesta final basada en el resultado de la herramienta anterior, asegurándote de incluir explícitamente la fuente o documento de referencia utilizado."))

            respuesta_ia = modelo_con_herramientas.invoke(mensajes)

        respuesta_texto = respuesta_ia.content
        if isinstance(respuesta_texto, list):
            respuesta_texto = " ".join(
                bloque.get("text", "") if isinstance(bloque, dict) else str(bloque)
                for bloque in respuesta_texto
            )
        if not str(respuesta_texto).strip():
            respuesta_texto = (
                "No pude completar la respuesta con la información disponible en la documentación oficial. "
                "¿Puedes reformular tu consulta con un poco más de detalle?"
            )
        fuentes = fuentes_detectadas

    except Exception as e:
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="ERROR_AGENTE",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={"error": str(e)}
        )
        return {
            "estado": "error",
            "codigo": "ERROR_INTERNO",
            "trace_id": trace_id,
            "colaborador": nombre,
            "area": area,
            "respuesta": "Ocurrió un problema técnico al procesar tu consulta. Por favor inténtalo nuevamente en unos segundos.",
            "fuentes": []
        }

    # 4. Auditoría Exitosa
    trace_id = registrar_evento_auditoria(
        email_usuario=email_colaborador,
        area_usuario=area,
        evento="CONSULTA_EXITOSA",
        pregunta=pregunta,
        estado_seguridad="APROBADO",
        detalles={"tipo_ejecucion": "Gemini Tool Binding Directo", "herramientas_ejecutadas": llamadas_ejecutadas, "fuentes": fuentes}
    )

    return {
        "estado": "exito",
        "codigo": None,
        "trace_id": trace_id,
        "colaborador": nombre,
        "area": area,
        "respuesta": respuesta_texto,
        "fuentes": fuentes
    }

if __name__ == "__main__":
    print("Probando Agente Onby con Tool Binding...")
    res = consultar_asistente_onby(
        email_colaborador="mauricio.cabellos@novapay.cl",
        pregunta="¿Quién es el VP de Ingeniería y a quién reporta?"
    )
    print("\nRespuesta Final:", res.get("respuesta"))
