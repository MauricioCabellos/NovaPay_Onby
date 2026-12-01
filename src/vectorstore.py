import os
import time
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from src.config import CHROMA_DB_DIR, GEMINI_API_KEY
from src.pipeline_texto import cargar_y_procesar_corpus

def obtener_embeddings():
    """Retorna la instancia de embeddings usando el nombre de modelo correcto para la nueva SDK de Google."""
    if not GEMINI_API_KEY:
        raise ValueError("La API Key de Gemini no está configurada para los embeddings.")
    # En la SDK moderna de Google GenAI, el modelo estándar de embeddings es 'text-embedding-004' (sin el prefijo 'models/')
    return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", google_api_key=GEMINI_API_KEY)

def inicializar_vectorstore(persist_directory: str = CHROMA_DB_DIR) -> Chroma:
    """Carga o inicializa la base de datos vectorial ChromaDB."""
    embeddings = obtener_embeddings()
    return Chroma(persist_directory=persist_directory, embedding_function=embeddings)

def indexar_corpus_si_no_existe():
    """
    Verifica si ChromaDB ya tiene fragmentos indexados. Si está vacía,
    procesa el corpus desde `data/corpus_onboarding/` y lo indexa automáticamente.
    """
    embeddings = obtener_embeddings()
    
    # Comprobamos si ya existe el directorio o si tiene colecciones
    vs = Chroma(persist_directory=CHROMA_DB_DIR, embedding_function=embeddings)
    
    # Verificamos cuántos documentos tiene la colección
    try:
        count = vs._collection.count()
    except Exception:
        count = 0

    if count == 0:
        print("La base de datos vectorial está vacía. Procesando e indexando el corpus de onboarding...")
        datos_crudos = cargar_y_procesar_corpus()
        
        if not datos_crudos:
            print("Advertencia: No se encontraron documentos para indexar en el corpus.")
            return vs

        # Convertimos los diccionarios a objetos Document de LangChain
        documentos = [
            Document(page_content=d["page_content"], metadata=d["metadata"])
            for d in datos_crudos
        ]

        # Indexamos por lotes para respetar el límite de peticiones por minuto del Free Tier
        batch_size = 25
        total = len(documentos)

        for inicio in range(0, total, batch_size):
            lote = documentos[inicio:inicio + batch_size]
            fin = min(inicio + batch_size, total)
            print(f"Indexando chunks {inicio + 1} a {fin} de {total}...")
            vs.add_documents(lote)

            # Espera solo si quedan más chunks por procesar
            if fin < total:
                print("Esperando 25s para no exceder la cuota por minuto...")
                time.sleep(25)

        print(f"Indexación completada con éxito. Total de chunks indexados: {total}")
    else:
        print(f"Base de datos vectorial cargada desde '{CHROMA_DB_DIR}'. Chunks existentes: {count}")

    return vs

def obtener_retriever_con_filtro(area_colaborador: str, k: int = 4):
    """
    Retorna un retriever configurado con filtrado por metadatos.
    Permite recuperar información general (aplicable a todos) + la específica del área del colaborador.
    """
    vs = inicializar_vectorstore()
    
    # Normalizamos el área
    area = area_colaborador.strip() if area_colaborador else "General"
    
    # Si el área es general o corporativa, filtramos solo general
    if area.lower() in ["general", "ejecutiva", "corporativo"]:
        filtro = {"area": "General"}
    else:
        # Chroma/LangChain permite operadores lógicos; 
        # Aquí traemos tanto lo general como lo específico de su área ($or)
        filtro = {
            "$or": [
                {"area": "General"},
                {"area": area}
            ]
        }

    retriever = vs.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": k,
            "filter": filtro
        }
    )
    return retriever

if __name__ == "__main__":
    # Prueba rápida al ejecutar directamente
    vectorstore = indexar_corpus_si_no_existe()
    print("Prueba de retriever para área 'TI':")
    retriever_ti = obtener_retriever_con_filtro("TI", k=2)
    resultados = retriever_ti.invoke("Cuáles son los equipos y software permitidos?")
    for i, r in enumerate(resultados, 1):
        print(f"[{i}] Fuente: {r.metadata.get('source')} | Área: {r.metadata.get('area')}")
        print(f"Contenido: {r.page_content[:150]}...\n")
