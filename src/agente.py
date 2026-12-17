import re
import time

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, ToolMessage

from src.config import (
    MODEL_NAME,
    GEMINI_API_KEY,
    COSTO_ENTRADA_POR_MILLON_USD,
    COSTO_SALIDA_POR_MILLON_USD,
)
from src.autenticacion import validar_acceso
from src.seguridad import preparar_prompt_seguro, IntentoDeInyeccionError, detectar_inyeccion
from src.auditoria import registrar_evento_auditoria
from src.prompts import construir_mensajes_iniciales
from src.vectorstore import indexar_corpus_si_no_existe
from src.herramientas import (
    buscar_en_documentacion_onboarding,
    consultar_directorio_empleados,
    calcular_vacaciones,
    consultar_cursos_rol
)

# 1. Aseguramos que el corpus RAG esté indexado al arrancar
vectorstore_global = indexar_corpus_si_no_existe()

# 2. Inicializamos el LLM modular (modelo de chat de LangChain)
modelo = ChatGoogleGenerativeAI(model=MODEL_NAME, google_api_key=GEMINI_API_KEY)

# 3. Agrupamos las herramientas oficiales de Onby (decorador @tool de LangChain)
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

MENSAJE_REFUERZO_CITACION = (
    "Por favor redacta la respuesta final basada en el resultado de la herramienta anterior, "
    "asegurándote de incluir explícitamente la fuente o documento de referencia utilizado."
)


# ==========================================
# Observabilidad (Requisito R12)
# ==========================================
def _ms(desde: float) -> float:
    """Convierte la diferencia con un instante de perf_counter a milisegundos."""
    return round((time.perf_counter() - desde) * 1000, 1)


def _calcular_costo_estimado(tokens_entrada: int, tokens_salida: int) -> float:
    """Calcula el costo estimado en USD a partir de las tarifas configuradas por millón de tokens."""
    costo = (
        tokens_entrada * COSTO_ENTRADA_POR_MILLON_USD
        + tokens_salida * COSTO_SALIDA_POR_MILLON_USD
    ) / 1_000_000
    return round(costo, 6)


def _metricas_iniciales() -> dict:
    return {
        "latencias_ms": {
            "autenticacion": 0.0,
            "seguridad": 0.0,
            "herramientas": 0.0,
            "modelo": 0.0,
            "total": 0.0,
        },
        "tokens_entrada": 0,
        "tokens_salida": 0,
    }


def _detalles_observabilidad(metricas: dict, inicio_total: float) -> dict:
    """Campos comunes de latencia, tokens y costo que se agregan a cada registro de consulta."""
    metricas["latencias_ms"]["total"] = _ms(inicio_total)
    tokens_entrada = metricas["tokens_entrada"]
    tokens_salida = metricas["tokens_salida"]
    return {
        "modelo": MODEL_NAME,
        "latencias_ms": {etapa: round(valor, 1) for etapa, valor in metricas["latencias_ms"].items()},
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_estimado_usd": _calcular_costo_estimado(tokens_entrada, tokens_salida),
    }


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


def _preparar_consulta(email_colaborador: str, pregunta: str, metricas: dict, inicio_total: float):
    """
    Valida la identidad del colaborador y la seguridad de la consulta.
    Retorna (contexto, None) si la consulta puede procesarse, o (None, resultado) si debe detenerse.
    """
    inicio = time.perf_counter()
    try:
        colaborador = validar_acceso(email_colaborador)
    except ValueError as e:
        metricas["latencias_ms"]["autenticacion"] = _ms(inicio)
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario="DESCONOCIDA",
            evento="ACCESO_DENEGADO",
            pregunta=pregunta,
            estado_seguridad="RECHAZADO_AUTENTICACION",
            detalles={
                "error": str(e),
                **_detalles_observabilidad(metricas, inicio_total),
            }
        )
        return None, {
            "estado": "rechazado",
            "codigo": "ACCESO_DENEGADO",
            "trace_id": trace_id,
            "respuesta": "No pude validar tu identidad corporativa. Verifica que tu correo esté registrado en el directorio de NovaPay.",
            "fuentes": []
        }
    metricas["latencias_ms"]["autenticacion"] = _ms(inicio)

    area = colaborador.get("area", "General")
    nombre = colaborador.get("nombre", "Colaborador")
    fecha_ingreso = colaborador.get("fecha_ingreso")

    # Validación de seguridad contra manipulación de instrucciones (Capa 3)
    inicio = time.perf_counter()
    try:
        system_instruction, _, _ = preparar_prompt_seguro(
            pregunta=pregunta,
            documentos=[],
            colaborador=colaborador
        )
    except IntentoDeInyeccionError as e:
        metricas["latencias_ms"]["seguridad"] = _ms(inicio)
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="INTENTO_PROMPT_INJECTION",
            pregunta=pregunta,
            estado_seguridad="BLOQUEADO_SEGURIDAD",
            detalles={
                "motivo": str(e),
                **_detalles_observabilidad(metricas, inicio_total),
            }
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
    metricas["latencias_ms"]["seguridad"] = _ms(inicio)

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
    metricas = _metricas_iniciales()
    inicio_total = time.perf_counter()

    contexto, error = _preparar_consulta(email_colaborador, pregunta, metricas, inicio_total)
    if error:
        yield {"tipo": "error", "resultado": error}
        return

    colaborador = contexto["colaborador"]
    nombre = contexto["nombre"]
    area = contexto["area"]
    fecha_ingreso = contexto["fecha_ingreso"]

    try:
        # Creamos un mapa de nombre de herramienta -> función para ejecución directa
        mapa_herramientas = {t.name: t for t in herramientas}

        # Plantilla LangChain con mensajes system y human separados (Requisito R4)
        mensajes = construir_mensajes_iniciales(pregunta, colaborador)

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
            inicio_modelo = time.perf_counter()
            try:
                for fragmento in modelo_con_herramientas.stream(mensajes):
                    respuesta_ia = fragmento if respuesta_ia is None else respuesta_ia + fragmento
                    texto_fragmento = getattr(fragmento, "text", "") or ""
                    if texto_fragmento:
                        texto_acumulado.append(texto_fragmento)
                        yield {"tipo": "chunk", "texto": texto_fragmento}
            finally:
                metricas["latencias_ms"]["modelo"] += _ms(inicio_modelo)

            # Uso de tokens reportado por el modelo (se acumula entre rondas de herramientas)
            if respuesta_ia is not None:
                uso = getattr(respuesta_ia, "usage_metadata", None) or {}
                metricas["tokens_entrada"] += int(uso.get("input_tokens", 0) or 0)
                metricas["tokens_salida"] += int(uso.get("output_tokens", 0) or 0)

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
                inicio_tool = time.perf_counter()
                try:
                    resultado_tool = tool_func.invoke(args_tool) if tool_func else "Herramienta no encontrada."
                except Exception as error_tool:
                    resultado_tool = f"No fue posible ejecutar la herramienta: {error_tool}"
                metricas["latencias_ms"]["herramientas"] += _ms(inicio_tool)

                # Registramos las fuentes que respaldan esta parte de la respuesta
                for fuente in extraer_fuentes(resultado_tool, nombre_tool):
                    if fuente not in fuentes_detectadas:
                        fuentes_detectadas.append(fuente)

                # En las herramientas de datos añadimos la fuente oficial para que el modelo la cite igual
                if nombre_tool in FUENTES_POR_HERRAMIENTA:
                    resultado_tool = f"{resultado_tool}\n\n(Fuente: {FUENTES_POR_HERRAMIENTA[nombre_tool]})"

                # El contenido de las herramientas se entrega delimitado y saneado (Capa 2 y Capa 3)
                contenido_tool = str(resultado_tool)
                if detectar_inyeccion(contenido_tool):
                    contenido_tool = (
                        "El contenido recuperado fue descartado por los protocolos de seguridad "
                        "de NovaPay."
                    )
                contenido_tool = f"<contexto>\n{contenido_tool}\n</contexto>"

                mensajes.append(ToolMessage(content=contenido_tool, tool_call_id=llamada["id"]))

            # Instrucción de apoyo para asegurar que la respuesta final incluya la fuente
            mensajes.append(HumanMessage(content=MENSAJE_REFUERZO_CITACION))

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
                "fuentes": fuentes_detectadas,
                **_detalles_observabilidad(metricas, inicio_total),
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
            detalles={
                "error": str(e),
                **_detalles_observabilidad(metricas, inicio_total),
            }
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
        metricas = _metricas_iniciales()
        trace_id = registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario="DESCONOCIDA",
            evento="ERROR_AGENTE",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={
                "error": "La consulta terminó sin entregar resultado",
                "modelo": MODEL_NAME,
                "latencias_ms": metricas["latencias_ms"],
                "tokens_entrada": 0,
                "tokens_salida": 0,
                "costo_estimado_usd": 0.0,
            }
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
