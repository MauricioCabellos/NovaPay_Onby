import json
from datetime import datetime
from langchain_core.tools import tool
from src.config import COLABORADORES_PATH
from src.vectorstore import obtener_retriever_con_filtro

# ==========================================
# 1. HERRAMIENTA RAG (Documentación Interna)
# ==========================================
@tool
def buscar_en_documentacion_onboarding(consulta: str, area_usuario: str = "General") -> str:
    """
    Busca información relevante en los manuales de onboarding corporativo de NovaPay 
    (políticas de vacaciones, beneficios, bonos, calendario laboral, software permitido y normativa legal).
    Usar cuando la pregunta es sobre procesos, reglas, fechas o políticas de la empresa.
    """
    try:
        retriever = obtener_retriever_con_filtro(area_colaborador=area_usuario, k=3)
        documentos = retriever.invoke(consulta)
        
        if not documentos:
            return "No se encontró información en la documentación oficial para esa consulta."
        
        # Consolidamos los fragmentos recuperados con sus fuentes
        resultados = []
        for i, doc in enumerate(documentos, 1):
            fuente = doc.metadata.get("source", "manual_general.md")
            resultados.append(f"[{i}] (Fuente: {fuente}) {doc.page_content}")
            
        return "\n\n".join(resultados)
    except Exception as e:
        return f"Error al consultar la documentación: {str(e)}"

# ==========================================
# 2. HERRAMIENTA DE DIRECTORIO DE PERSONAL
# ==========================================
@tool
def consultar_directorio_empleados(nombre_o_correo: str) -> str:
    """
    Busca los datos de contacto, cargo, área y jefatura (a quién reporta) de un colaborador 
    en el directorio oficial de NovaPay. 
    Usar cuando el usuario pregunta por el correo, cargo o jefe de un compañero o directivo.
    """
    try:
        with open(COLABORADORES_PATH, "r", encoding="utf-8") as f:
            colaboradores = json.load(f)
            
        busqueda = nombre_o_correo.strip().lower()
        coincidencias = []
        
        for c in colaboradores:
            if busqueda in c.get("nombre", "").lower() or busqueda in c.get("email", "").lower() or busqueda in c.get("cargo", "").lower():
                coincidencias.append(
                    f"• Nombre: {c.get('nombre')}\n"
                    f"  Correo: {c.get('email')}\n"
                    f"  Área / Cargo: {c.get('area')} - {c.get('cargo')}\n"
                    f"  Reporta a: {c.get('reporta_a')}\n"
                    f"  Tipo de Contrato: {c.get('tipo_contrato')}"
                )
                
        if not coincidencias:
            return f"No se encontraron colaboradores que coincidan con '{nombre_o_correo}' en el directorio."
            
        return "\n\n".join(coincidencias[:5]) # Retornamos hasta 5 coincidencias relevantes
    except Exception as e:
        return f"Error al consultar el directorio de empleados: {str(e)}"

# ==========================================
# 3. HERRAMIENTA DE CÁLCULO DE VACACIONES
# ==========================================
@tool
def calcular_vacaciones(fecha_ingreso_str: str) -> str:
    """
    Calcula los días hábiles de vacaciones acumulados de forma proporcional y el estado 
    de elegibilidad (según el requisito de los 6 meses desde el ingreso) basado en la fecha de ingreso.
    Usar cuando el colaborador pregunta cuántos días de vacaciones tiene disponibles o cuándo puede tomarlas.
    """
    try:
        fecha_ingreso = datetime.strptime(fecha_ingreso_str, "%Y-%m-%d")
        hoy = datetime.now()
        
        if fecha_ingreso > hoy:
            return "La fecha de ingreso es posterior al día de hoy. Por favor verifica los datos."
            
        # Cálculo de meses trabajados
        diferencia_dias = (hoy - fecha_ingreso).days
        meses_trabajados = diferencia_dias / 30.44
        
        # Política NovaPay: 1.25 días por mes trabajado (15 días al año)
        dias_acumulados = round(meses_trabajados * 1.25, 1)
        
        # Elegibilidad: primeros 6 meses de carencia
        elegible = meses_trabajados >= 6
        
        mensaje_elegibilidad = (
            "Cumples con el período mínimo de 6 meses, por lo que puedes hacer uso de tus días acumulados solicitándolos con 15 días de anticipación. Coordina con tu jefatura."
            if elegible else
            "Aún no cumples con el período mínimo de 6 meses desde tu fecha de ingreso. Podrás solicitar el uso de tus días acumulados una vez cumplido dicho plazo."
        )
        
        return (
            f"Fecha de ingreso registrada: {fecha_ingreso_str}\n"
            f"Tiempo en la empresa: {round(meses_trabajados, 1)} meses (~{round(diferencia_dias / 365.25, 1)} años).\n"
            f"Días hábiles acumulados estimados: {dias_acumulados} días.\n"
            f"Estado de elegibilidad: {mensaje_elegibilidad}"
        )
    except ValueError:
        return "Formato de fecha inválido. Utiliza el formato YYYY-MM-DD (ej. 2026-10-01)."
    except Exception as e:
        return f"Error al calcular las vacaciones: {str(e)}"

# ==========================================
# 4. HERRAMIENTA DE CURSOS Y E-LEARNING POR ÁREA
# ==========================================
@tool
def consultar_cursos_rol(area: str) -> str:
    """
    Consulta el catálogo de cursos e-learning obligatorios y optativos específicos 
    para un área o departamento de NovaPay (ej. TI, Ventas, Marketing, Finanzas, etc.).
    Usar cuando el colaborador pregunta qué capacitaciones debe realizar.
    """
    area_normalizada = area.strip().capitalize()
    
    # Catálogo de cursos corporativos por área (respaldado por los manuales del corpus)
    cursos_por_area = {
        "Ti": (
            "Cursos Obligatorios para TI:\n"
            "1. Inducción a la Arquitectura de Seguridad y VPN NovaPay (Obligatorio - 4 hrs)\n"
            "2. Estándares de Código y Git Flow en NovaPay (Obligatorio - 3 hrs)\n"
            "3. Protocolos de Ciberseguridad y Prevención OWASP (Obligatorio - 5 hrs)\n"
            "Cursos Optativos:\n"
            "• AWS y Cloud Infrastructure Avanzado\n"
            "• CI/CD Pipelines con GitHub Actions"
        ),
        "Ventas": (
            "Cursos Obligatorios para Ventas:\n"
            "1. Metodología Comercial y CRM NovaPay (Obligatorio - 4 hrs)\n"
            "2. Prevención de Lavado de Activos y KYC Comercial (Obligatorio - 3 hrs)\n"
            "3. Negociación B2B Fintech (Obligatorio - 4 hrs)\n"
            "Cursos Optativos:\n"
            "• Técnicas de Cierre para Enterprise\n"
            "• Productos Financieros y Pasarelas de Pago"
        ),
        "Marketing": (
            "Cursos Obligatorios para Marketing:\n"
            "1. Lineamientos de Marca y Tone of Voice NovaPay (Obligatorio - 2 hrs)\n"
            "2. Privacidad de Datos y Publicidad Digital (Obligatorio - 3 hrs)\n"
            "Cursos Optativos:\n"
            "• Growth Hacking para Fintech\n"
            "• SEO y Analítica Web Avanzada"
        ),
        "General": (
            "Cursos Obligatorios Generales (Todos los colaboradores):\n"
            "1. Inducción General a la Cultura y Valores NovaPay (Obligatorio - 2 hrs)\n"
            "2. Cumplimiento Normativo y Ley Karin (Obligatorio - 2 hrs)\n"
            "3. Ciberseguridad Básica y Phishing (Obligatorio - 1 hr)"
        )
    }
    
    # Buscamos el área específica, si no existe retornamos los generales
    info_cursos = cursos_por_area.get(area_normalizada, cursos_por_area["General"])
    return f"Catálogo de capacitación para el área de [{area_normalizada}]:\n\n{info_cursos}"
