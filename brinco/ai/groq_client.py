"""Cliente HTTP mínimo para la API de Groq (compatible con OpenAI)."""
import logging

import requests

from brinco import config

log = logging.getLogger(__name__)

# Mensajes que dice Brinco cuando la API falla.
ERROR_MESSAGES = {
    401: "Mi clave no sirve.",
    404: "Ese modelo no existe.",
    429: "Estoy saturado. Esperá un poco.",
}


class AIError(Exception):
    """Error al hablar con el modelo; el mensaje es apto para mostrarle al usuario."""


def chat(messages, temperature=0.85, max_tokens=180, json_mode=False, timeout=config.AI_TIMEOUT_S) -> str:
    """Manda una conversación al modelo y devuelve el texto de la respuesta."""
    if not config.GROQ_API_KEY:
        raise AIError("No tengo clave configurada.")

    body = {
        "model": config.GROQ_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}

    try:
        response = requests.post(
            config.GROQ_URL,
            json=body,
            headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
            timeout=timeout,
        )
    except requests.Timeout:
        raise AIError("Tardé demasiado. Repetímelo.")
    except requests.RequestException as error:
        log.error("Error de red con Groq: %s", error)
        raise AIError("Se me nubló la cabeza.")

    if not response.ok:
        log.error("Groq respondió %s: %s", response.status_code, response.text[:300])
        raise AIError(ERROR_MESSAGES.get(response.status_code, "Algo falló al pensar."))

    try:
        return response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError):
        raise AIError("Se me nubló la cabeza.")
