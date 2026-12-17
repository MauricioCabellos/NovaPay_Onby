import os
from dotenv import load_dotenv

# Cargamos las variables de entorno desde el archivo .env (si existe)
load_dotenv()

# Credenciales y constantes del LLM
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite")

# Tarifas estimadas por millón de tokens (USD) para calcular el costo en los logs.
# Son configurables por variable de entorno porque los precios del proveedor pueden cambiar.
COSTO_ENTRADA_POR_MILLON_USD = float(os.getenv("COSTO_ENTRADA_POR_MILLON_USD", "0.10"))
COSTO_SALIDA_POR_MILLON_USD = float(os.getenv("COSTO_SALIDA_POR_MILLON_USD", "0.40"))

# Rutas de almacenamiento y datos
CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "chroma_db")
COLABORADORES_PATH = "data/colaboradores.json"
CORPUS_PATH = "data/corpus_onboarding"
