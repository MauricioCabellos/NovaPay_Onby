"""
Comandos de indexación y búsqueda del corpus RAG de Onby (Requisito R6).

Uso (desde la raíz del repositorio, con el entorno virtual activo):

    python3 -m src.rag_indexer indexar
        Indexa el corpus de data/corpus_onboarding/ solo si la base vectorial está vacía.
        Re-ejecutarlo no duplica fragmentos: avisa cuántos chunks existentes hay y termina.

    python3 -m src.rag_indexer indexar --forzar
        Elimina el índice actual y lo reconstruye desde cero (útil tras actualizar manuales).

    python3 -m src.rag_indexer buscar "¿Cuántos días de vacaciones tengo?" --area TI --k 3
        Ejecuta una búsqueda de prueba y muestra los fragmentos recuperados con su fuente.
"""

import argparse
import sys

from src import vectorstore


def indexar(forzar: bool = False):
    """Indexa el corpus de forma idempotente. Con forzar=True reconstruye el índice."""
    if forzar:
        try:
            vs = vectorstore.inicializar_vectorstore()
            vs.delete_collection()
            print("Índice anterior eliminado. Se reconstruirá desde cero.")
        except Exception as error:
            print(f"No se encontró un índice previo que eliminar: {error}")

    vs = vectorstore.indexar_corpus_si_no_existe()
    try:
        total = vs._collection.count()
    except Exception:
        total = None
    return total


def buscar(consulta: str, area: str = "General", k: int = 3) -> list:
    """Realiza una búsqueda semántica de prueba y muestra los chunks recuperados."""
    retriever = vectorstore.obtener_retriever_con_filtro(area_colaborador=area, k=k)
    documentos = retriever.invoke(consulta)

    if not documentos:
        print(f"No se encontraron fragmentos para '{consulta}' (área: {area}).")
        return []

    print(f"Fragmentos recuperados para '{consulta}' (área: {area}, k={k}):\n")
    for i, doc in enumerate(documentos, 1):
        metadata = getattr(doc, "metadata", {}) or {}
        contenido = " ".join(str(doc.page_content).split())
        print(
            f"[{i}] Fuente: {metadata.get('source', 'Desconocida')} | "
            f"Área: {metadata.get('area', 'General')} | "
            f"Chunk: {metadata.get('chunk_index', '-')}"
        )
        print(f"    {contenido[:300]}{'...' if len(contenido) > 300 else ''}\n")

    return documentos


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Indexación y búsqueda del corpus RAG de Onby")
    subcomandos = parser.add_subparsers(dest="comando", required=True)

    p_indexar = subcomandos.add_parser(
        "indexar", help="Indexa el corpus si aún no está indexado (no duplica al re-ejecutar)"
    )
    p_indexar.add_argument(
        "--forzar", action="store_true", help="Borra el índice actual y lo reconstruye desde cero"
    )

    p_buscar = subcomandos.add_parser(
        "buscar", help="Muestra los chunks recuperados para una consulta de prueba"
    )
    p_buscar.add_argument("consulta", help="Pregunta o texto a buscar en el corpus")
    p_buscar.add_argument("--area", default="General", help="Área del colaborador (por defecto General)")
    p_buscar.add_argument("--k", type=int, default=3, help="Cantidad de fragmentos a recuperar")

    args = parser.parse_args(argv)

    if args.comando == "indexar":
        total = indexar(forzar=args.forzar)
        if total is not None:
            print(f"Estado final del índice: {total} chunks.")
    else:
        buscar(args.consulta, area=args.area, k=args.k)
    return 0


if __name__ == "__main__":
    sys.exit(main())
