import os
from langchain_text_splitters import RecursiveCharacterTextSplitter

def obtener_nombre_amigable_fuente(nombre_archivo: str) -> str:
    """Traduce nombres técnicos de archivos markdown a nombres amigables corporativos para el usuario."""
    mapa_nombres = {
        "01-empresa.md": "Manual General de Empresa",
        "02-empleados.md": "Directorio Corporativo de Colaboradores",
        "03-onboarding-guias.md": "Guías de Onboarding por Rol",
        "04-cursos-elearning.md": "Catálogo de Cursos E-learning",
        "05-beneficios.md": "Documento de Beneficios y Compensaciones",
        "06-calendario-laboral.md": "Calendario Laboral y Vacaciones",
        "07-software-politica.md": "Política de Software y TI",
        "08-legal-cumplimiento.md": "Normativa Legal y Cumplimiento",
        "09-gestion-problemas.md": "Protocolo de Gestión de Problemas",
        "10-recursos-internos.md": "Recursos Internos y Canales de Soporte",
        "manual_general.md": "Manual General de Onboarding"
    }
    return mapa_nombres.get(nombre_archivo, "Documentación Oficial NovaPay")

def determinar_area_por_archivo(nombre_archivo: str) -> str:
    """
    Determina el área aplicable según el nombre del archivo del corpus.
    Por defecto, la mayoría de manuales son 'General' (aplican a todos).
    """
    nombre = nombre_archivo.lower()
    if "04-cursos-elearning" in nombre or "03-onboarding-guias" in nombre:
        return "General"
    elif "07-software-politica" in nombre:
        return "TI"
    else:
        return "General"

def cargar_y_procesar_corpus(corpus_path: str = "data/corpus_onboarding") -> list:
    """
    Lee todos los archivos markdown del directorio de corpus,
    aplica RecursiveCharacterTextSplitter y retorna una lista de documentos 
    con su contenido y metadatos limpios y amigables listos para ChromaDB.
    """
    if not os.path.exists(corpus_path):
        raise FileNotFoundError(f"No se encontró el directorio de corpus en: {corpus_path}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", " ", ""]
    )

    documentos_procesados = []

    for archivo in os.listdir(corpus_path):
        if archivo.endswith(".md"):
            ruta_archivo = os.path.join(corpus_path, archivo)
            area_base = determinar_area_por_archivo(archivo)
            fuente_amigable = obtener_nombre_amigable_fuente(archivo)

            try:
                with open(ruta_archivo, "r", encoding="utf-8") as f:
                    contenido = f.read()
            except Exception as e:
                print(f"Error leyendo el archivo {archivo}: {e}")
                continue

            chunks = splitter.split_text(contenido)

            for i, chunk in enumerate(chunks):
                doc_info = {
                    "page_content": chunk,
                    "metadata": {
                        "source": fuente_amigable,
                        "area": area_base,
                        "chunk_index": i
                    }
                }
                documentos_procesados.append(doc_info)

    return documentos_procesados

if __name__ == "__main__":
    docs = cargar_y_procesar_corpus()
    print(f"Total de fragmentos (chunks) generados: {len(docs)}")
