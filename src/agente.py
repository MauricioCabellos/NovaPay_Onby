from langchain_google_genai import ChatGoogleGenerativeAI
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
        registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario="DESCONOCIDA",
            evento="ACCESO_DENEGADO",
            pregunta=pregunta,
            estado_seguridad="RECHAZADO_AUTENTICACION",
            detalles={"error": str(e)}
        )
        return {
            "estado": "error",
            "mensaje": str(e)
        }

    area = colaborador.get("area", "General")
    nombre = colaborador.get("nombre", "Colaborador")

    # 2. Validación de Seguridad
    try:
        system_instruction, prompt_usuario, descartados = preparar_prompt_seguro(
            pregunta=pregunta,
            documentos=[],
            colaborador=colaborador
        )
    except IntentoDeInyeccionError as e:
        registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="INTENTO_PROMPT_INJECTION",
            pregunta=pregunta,
            estado_seguridad="BLOQUEADO_SEGURIDAD",
            detalles={"motivo": str(e)}
        )
        return {
            "estado": "bloqueado",
            "mensaje": f"Hola {nombre}. Esta consulta ha sido bloqueada por nuestros protocolos de seguridad. ¿En qué más puedo ayudarte hoy?"
        }

    # 3. Invocación al LLM con herramientas
    try:
        # Creamos un mapa de nombre de herramienta -> función para ejecución directa
        mapa_herramientas = {t.name: t for t in herramientas}
        
        # Mensaje con system instruction y regla estricta de citación
        instruccion_citacion = (
            "\nREGLA ESTRICTA DE CITACIÓN: Al final de tu respuesta, DEBES incluir obligatoriamente "
            "la fuente de donde obtuviste la información (por ejemplo: 'Fuente: 02-onboarding-guias.md .' o 'Fuente: Colaboradores' )."
        )
        mensajes = [
            ("system", system_instruction + f"\nContexto del usuario: Nombre={nombre}, Área={area}" + instruccion_citacion),
            ("human", pregunta)
        ]

        # Primera invocación al modelo
        respuesta_ia = modelo_con_herramientas.invoke(mensajes)
        
        # Verificamos si el modelo decidió invocar una herramienta (tool_calls)
        if respuesta_ia.tool_calls:
            # Tomamos la primera llamada a herramienta solicitada
            llamada = respuesta_ia.tool_calls[0]
            nombre_tool = llamada["name"]
            args_tool = llamada["args"]
            
            # Ajuste automático de parámetros según la herramienta
            if nombre_tool == "buscar_en_documentacion_onboarding" and "area_usuario" not in args_tool:
                args_tool["area_usuario"] = area

            print(f"\n[Agent Tool Call detected]: {nombre_tool} con argumentos {args_tool}")
            
            # Ejecutamos la herramienta seleccionada
            tool_func = mapa_herramientas.get(nombre_tool)
            if tool_func:
                resultado_tool = tool_func.invoke(args_tool)
            else:
                resultado_tool = "Herramienta no encontrada."

            # Segunda invocación al modelo pasándole el resultado de la herramienta para que redacte la respuesta final
            mensajes.append(respuesta_ia)
            from langchain_core.messages import ToolMessage
            mensajes.append(ToolMessage(content=str(resultado_tool), tool_call_id=llamada["id"]))
            
            # Forzamos una instrucción de apoyo para garantizar que incluya la fuente devuelta por la tool
            mensajes.append(("human", "Por favor redacta la respuesta final basada en el resultado de la herramienta anterior, asegurándote de incluir explícitamente la fuente o documento de referencia utilizado."))
            
            respuesta_final = modelo_con_herramientas.invoke(mensajes)
            respuesta_texto = respuesta_final.content
        else:
            respuesta_texto = respuesta_ia.content

    except Exception as e:
        registrar_evento_auditoria(
            email_usuario=email_colaborador,
            area_usuario=area,
            evento="ERROR_AGENTE",
            pregunta=pregunta,
            estado_seguridad="ERROR",
            detalles={"error": str(e)}
        )
        return {
            "estado": "error",
            "mensaje": f"Ocurrió un error al procesar tu consulta con Onby: {str(e)}"
        }

    # 4. Auditoría Exitosa
    trace_id = registrar_evento_auditoria(
        email_usuario=email_colaborador,
        area_usuario=area,
        evento="CONSULTA_EXITOSA",
        pregunta=pregunta,
        estado_seguridad="APROBADO",
        detalles={"tipo_ejecucion": "Gemini Tool Binding Directo"}
    )

    return {
        "estado": "exito",
        "trace_id": trace_id,
        "colaborador": nombre,
        "area": area,
        "respuesta": respuesta_texto
    }

if __name__ == "__main__":
    print("Probando Agente Onby con Tool Binding...")
    res = consultar_asistente_onby(
        email_colaborador="mauricio.cabellos@novapay.cl",
        pregunta="¿Quién es el VP de Ingeniería y a quién reporta?"
    )
    print("\nRespuesta Final:", res.get("respuesta"))
