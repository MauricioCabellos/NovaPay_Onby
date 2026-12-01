import json
import os
from src.config import COLABORADORES_PATH

def cargar_colaboradores() -> list[dict]:
    """Carga la lista completa de colaboradores desde el archivo JSON."""
    if not os.path.exists(COLABORADORES_PATH):
        raise FileNotFoundError(f"No se encontró el archivo de colaboradores en: {COLABORADORES_PATH}")
    
    with open(COLABORADORES_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            raise ValueError(f"El archivo {COLABORADORES_PATH} no tiene un formato JSON válido.")

def autenticar_colaborador(email: str) -> dict | None:
    """
    Busca un colaborador por su correo corporativo.
    Retorna el diccionario con sus datos (nombre, área, cargo, reporta_a, fecha_ingreso, tipo_contrato) 
    o None si no existe.
    """
    if not email:
        return None
    
    email_limpio = email.strip().lower()
    colaboradores = cargar_colaboradores()
    
    for colab in colaboradores:
        if colab.get("email", "").strip().lower() == email_limpio:
            return colab
            
    return None

def validar_acceso(email: str) -> dict:
    """
    Valida el acceso del colaborador y lanza una excepción si no es válido,
    o retorna su perfil completo si es encontrado.
    """
    colaborador = autenticar_colaborador(email)
    if not colaborador:
        raise ValueError(f"Acceso denegado: El correo '{email}' no se encuentra registrado en el directorio de NovaPay.")
    return colaborador
