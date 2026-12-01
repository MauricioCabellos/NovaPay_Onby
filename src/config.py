import os
from dotenv import load_dotenv

# Cargamos las variables de entorno desde el archivo .env (si existe)
load_dotenv()

# Credenciales y constantes del LLM
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite")

# Rutas de almacenamiento y datos
CHROMA_DB_DIR = os.getenv("CHROMA_DB_DIR", "chroma_db")
COLABORADORES_PATH = "data/colaboradores.json"
CORPUS_PATH = "data/corpus_onboarding"
