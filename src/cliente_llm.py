import os
import requests
import json
import re
import time
from src.config import GEMINI_API_KEY, MODEL_NAME

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"

def armar_peticion(pregunta: str, system_instruction: str, modelo: str = MODEL_NAME, response_schema: dict = None):
    """Construye la URL y el cuerpo JSON de la petición para la API de Gemini."""
    if not pregunta:
        raise ValueError("La pregunta no puede estar vacía.")
    if not GEMINI_API_KEY:
        raise ValueError("La API Key de Gemini no está configurada en las variables de entorno.")

    url = f"{URL_BASE}{modelo}:generateContent?key={GEMINI_API_KEY}"
    body = {
        "systemInstruction": {
            "parts": [{"text": system_instruction}]
        },
        "contents": [
            {"parts": [{"text": pregunta}]}
        ]
    }

    if response_schema is not None:
        body["generationConfig"] = {
            "responseMimeType": "application/json",
            "responseSchema": response_schema
        }
    
    return url, body

def enviar_peticion(url: str, body: dict) -> dict:
    """Envía la solicitud HTTP al proveedor con manejo de errores y códigos de estado."""
    try:
        respuesta = requests.post(url, json=body, timeout=30)
    except requests.exceptions.ConnectionError:
        raise RuntimeError("No se pudo conectar con el servicio. Intenta de nuevo en unos momentos.")
    except requests.exceptions.Timeout:
        raise RuntimeError("Se agotó el tiempo de espera para la solicitud. Intenta de nuevo en unos momentos.")

    if respuesta.status_code in (401, 403):
        raise ValueError("Credencial inválida o sin permiso. Revisa tu GEMINI_API_KEY en el archivo .env")

    if respuesta.status_code >= 500:
        raise TimeoutError("El proveedor no pudo procesar la petición. Intenta de nuevo en unos momentos.")

    if respuesta.status_code == 429:
        segundos = respuesta.headers.get("Retry-After")
        mensaje = f"Límite excedido (Rate Limit). Reintentar en {segundos}s." if segundos else "Límite excedido."
        raise TimeoutError(mensaje)
    
    if respuesta.status_code != 200:
        raise RuntimeError(f"Error en la petición. Status code: {respuesta.status_code} - {respuesta.text}")

    try:
        return respuesta.json()
    except requests.exceptions.JSONDecodeError:
        raise RuntimeError("La respuesta del servicio no llegó en el formato JSON esperado.")

def extraer_texto(datos: dict) -> str:
    """Extrae el texto de la respuesta cruda devuelta por el LLM."""
    try:
        return datos["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError):
        raise RuntimeError("La estructura de la respuesta del modelo no es la esperada.")
