"""Cliente HTTP mínimo para la API de Groq (compatible con OpenAI)."""
import logging
import re
import time
from dataclasses import dataclass

import requests

from brinco import config

log = logging.getLogger(__name__)

# Mensajes que dice Brinco cuando la API falla.
ERROR_MESSAGES = {
    401: "Mi clave no sirve. Revisa el archivo .env.",
    404: "Ese modelo de IA ya no existe. Cámbialo en .env.",
    413: "Me mandaste algo demasiado largo.",
    429: "Estoy saturada. Espera un ratito.",
}


class AIError(Exception):
    """Error al hablar con el modelo; el mensaje es apto para mostrarle al usuario."""

    def __init__(self, message: str, status: int = 0, retry_after: float = 0.0, failed_text: str = ""):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after    # segundos que Groq pide esperar (429)
        self.failed_text = failed_text    # texto que el modelo dio cuando no armó bien el JSON

    @property
    def rate_limited(self) -> bool:
        return self.status == 429

    @property
    def retryable(self) -> bool:
        """Errores pasajeros: JSON mal armado por el modelo, servidor caído, red."""
        return self.status in (0, 400, 500, 502, 503)


@dataclass
class Completion:
    text: str
    tokens: int


def _error_from(response, model) -> AIError:
    log.error("Groq respondió %s (%s): %s", response.status_code, model, response.text[:300])
    retry_after, failed_text = 0.0, ""
    try:
        error = response.json().get("error", {})
        failed_text = error.get("failed_generation") or ""
        match = re.search(r"try again in ([\d.]+)s", error.get("message", ""))
        retry_after = float(match.group(1)) if match else float(response.headers.get("retry-after", 0) or 0)
    except (ValueError, AttributeError):
        pass
    message = ERROR_MESSAGES.get(response.status_code, "Algo falló al pensar.")
    return AIError(message, response.status_code, retry_after, failed_text)


def chat(messages, model=None, temperature=0.8, max_tokens=300, json_mode=False,
         timeout=config.AI_TIMEOUT_S, max_wait=0.0) -> Completion:
    """Manda una conversación al modelo y devuelve el texto de la respuesta.

    max_wait: si Groq pide esperar (límite por minuto) hasta esos segundos,
    espera y reintenta una vez en vez de fallar.
    """
    try:
        return _chat_once(messages, model, temperature, max_tokens, json_mode, timeout)
    except AIError as error:
        if error.rate_limited and 0 < error.retry_after <= max_wait:
            log.info("Límite por minuto de Groq: espero %.1f s", error.retry_after)
            time.sleep(error.retry_after + 0.3)
            return _chat_once(messages, model, temperature, max_tokens, json_mode, timeout)
        raise


def _chat_once(messages, model, temperature, max_tokens, json_mode, timeout) -> Completion:
    if not config.GROQ_API_KEY:
        raise AIError("No tengo clave de IA. Pon tu GROQ_API_KEY en el archivo .env.", 401)

    model = model or config.GROQ_MODEL
    body = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if model.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"      # piensa poco: más rápido y gasta menos

    try:
        response = requests.post(config.GROQ_URL, json=body, timeout=timeout,
                                 headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"})
    except requests.Timeout:
        raise AIError("Tardé demasiado en pensar. Repítemelo.")
    except requests.RequestException as error:
        log.error("Error de red con Groq: %s", error)
        raise AIError("No tengo internet, creo.")

    if not response.ok:
        raise _error_from(response, model)

    try:
        data = response.json()
        text = data["choices"][0]["message"]["content"] or ""
        tokens = int(data.get("usage", {}).get("total_tokens", 0))
    except (ValueError, KeyError, IndexError, TypeError):
        raise AIError("Se me nubló la cabeza.")
    log.info("IA %s: %s tokens", model, tokens)
    return Completion(text, tokens)
