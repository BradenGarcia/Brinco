"""Funciones de alto nivel para hablar con la IA.

- converse():        charla (modelo inteligente).
- react_to_event():  reacción emocional a algo que pasó (modelo rápido).
- fun_facts():       8 datos curiosos en una sola llamada (modelo rápido).
- summarize():       actualiza la memoria de largo plazo (modelo rápido).

Todo lo que devuelve el modelo se valida contra listas cerradas antes de usarse.
Cada resultado trae `tokens` para llevar la cuenta del consumo.
"""
import json
import logging
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from brinco import config
from brinco.actions import CLOSABLE, OPENABLE, SEARCH_SITES
from brinco.ai import prompts
from brinco.ai.groq_client import AIError, chat
from brinco.behavior.events import Reaction
from brinco.behavior.mood import AI_EMOTIONS, PetState, clamp

log = logging.getLogger(__name__)
EMOTION_VALUES = {e.value: e for e in AI_EMOTIONS}


@dataclass
class Reply:
    """Respuesta de chat ya validada."""
    ok: bool
    text: str
    emotion: PetState = PetState.HAPPY
    affinity: int = 0
    actions: List[str] = field(default_factory=list)
    close: List[str] = field(default_factory=list)
    reminder: Optional[Tuple[str, int]] = None   # (texto, minutos)
    search: Optional[Tuple[str, str]] = None     # (sitio, consulta)
    remember: Optional[str] = None               # dato nuevo sobre el usuario
    weather_city: Optional[str] = None
    wants_to_extend: bool = False
    tokens: int = 0
    rate_limited: bool = False

    @classmethod
    def error(cls, message: str, rate_limited: bool = False) -> "Reply":
        return cls(ok=False, text=message, emotion=PetState.SAD, rate_limited=rate_limited)


def extract_json(text: str) -> dict:
    """Saca el objeto JSON aunque venga envuelto en ``` o con texto alrededor."""
    clean = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    clean = re.sub(r"^```(?:json)?|```$", "", clean.strip(), flags=re.IGNORECASE).strip()
    start, end = clean.find("{"), clean.rfind("}")
    if start != -1 and end != -1:
        clean = clean[start:end + 1]
    data = json.loads(clean)
    if not isinstance(data, dict):
        raise ValueError("La respuesta no es un objeto JSON")
    return data


def _number(value, low, high, default=0):
    if isinstance(value, bool):
        return default
    if isinstance(value, str):
        try:
            value = float(value.replace(",", "."))
        except ValueError:
            return default
    if isinstance(value, (int, float)):
        return clamp(value, low, high)
    return default


def _text(value, limit) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def parse_reply(data: dict) -> Reply:
    """Convierte el JSON del modelo en un Reply seguro (filtra todo lo inválido)."""
    text = _text(data.get("respuesta"), 700) or "No supe qué decir."
    emotion = EMOTION_VALUES.get(data.get("emocion"), PetState.HAPPY)

    def names_in(key, allowed):
        raw = data.get(key)
        return list(dict.fromkeys(n for n in raw if n in allowed)) if isinstance(raw, list) else []

    reminder = None
    raw = data.get("recordatorio")
    if isinstance(raw, dict):
        minutes = _number(raw.get("minutos"), 1, 10080, default=None)   # entre 1 minuto y 1 semana
        if _text(raw.get("texto"), 120) and minutes:
            reminder = (_text(raw.get("texto"), 120), round(minutes))

    search = None
    raw = data.get("busqueda")
    if isinstance(raw, dict) and raw.get("sitio") in SEARCH_SITES:
        search = (raw["sitio"], _text(raw.get("consulta"), 200))

    return Reply(
        ok=True,
        text=text,
        emotion=emotion,
        affinity=round(_number(data.get("afinidad"), -config.MAX_AI_AFFINITY_CHANGE, config.MAX_AI_AFFINITY_CHANGE)),
        actions=names_in("acciones", OPENABLE),
        close=names_in("cerrar", CLOSABLE),
        reminder=reminder,
        search=search,
        remember=_text(data.get("recordar"), 150) or None,
        weather_city=_text(data.get("clima"), 60) or None,
        wants_to_extend=data.get("quiereExtenderse") is True,
    )


def _ask_json(messages, model, temperature, max_tokens, max_wait=0.0):
    """Pide JSON al modelo. Devuelve (dict, tokens)."""
    completion = chat(messages, model=model, temperature=temperature,
                      max_tokens=max_tokens, json_mode=True, max_wait=max_wait)
    return extract_json(completion.text), completion.tokens


JSON_REMINDER = {"role": "system", "content": "Responde con el objeto JSON indicado (claves en español)."}


def converse(message: str, history: list, ctx: prompts.Context, allow_long: bool = False) -> Reply:
    messages = [{"role": "system", "content": prompts.chat_prompt(ctx, allow_long)},
                *history, {"role": "user", "content": message}, JSON_REMINDER]
    try:
        data, tokens = _ask_json(messages, config.GROQ_MODEL, 0.75, 900 if allow_long else 600, max_wait=20)
    except AIError as error:
        if error.failed_text and not error.failed_text.lstrip().startswith("{"):
            # El modelo respondió bien pero en texto común: se usa igual.
            return Reply(ok=True, text=error.failed_text.strip()[:700])
        return Reply.error(str(error), rate_limited=error.rate_limited)
    except ValueError as error:
        log.error("Respuesta del modelo inválida: %s", error)
        return Reply.error("Se me nubló la cabeza. ¿Me lo repites?")
    reply = parse_reply(data)
    reply.tokens = tokens
    return reply


def react_to_event(what_happened: str, ctx: prompts.Context):
    """Reacción de la IA a un evento. Devuelve (Reaction | None, tokens, rate_limited)."""
    messages = [{"role": "user", "content": prompts.reaction_prompt(ctx, what_happened)}]
    try:
        data, tokens = _ask_json(messages, config.GROQ_MODEL, 0.9, 400)
    except AIError as error:
        return None, 0, error.rate_limited
    except ValueError:
        return None, 0, False
    emotion = EMOTION_VALUES.get(data.get("emocion"))
    if emotion is None:
        return None, tokens, False
    reaction = Reaction(
        emotion=emotion,
        text=_text(data.get("respuesta"), 160) or None,
        valence=_number(data.get("animo"), -0.5, 0.5),
        affinity=round(_number(data.get("afinidad"), -3, 3)),
        from_ai=True,
    )
    return reaction, tokens, False


def fun_facts(avoid: list):
    """Devuelve (lista de datos curiosos, tokens). Lista vacía si falla."""
    try:
        data, tokens = _ask_json([{"role": "user", "content": prompts.fun_facts_prompt(avoid)}],
                                 config.GROQ_FAST_MODEL, 1.0, 900)
    except (AIError, ValueError):
        return [], 0
    facts = data.get("datos")
    if not isinstance(facts, list):
        return [], tokens
    return [_text(f, 200) for f in facts if _text(f, 200)][:8], tokens


def summarize(previous_summary: str, known_facts: list, exchanges: list):
    """Devuelve (resumen, hechos, tokens); si algo falla, los mismos de antes."""
    if not exchanges:
        return previous_summary, known_facts, 0
    conversation = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else config.APP_NAME}: {m['content']}" for m in exchanges)
    prompt = prompts.summary_prompt(previous_summary, known_facts, conversation)
    try:
        data, tokens = _ask_json([{"role": "user", "content": prompt}], config.GROQ_FAST_MODEL, 0.3, 700)
    except (AIError, ValueError) as error:
        log.error("No se pudo resumir: %s", error)
        return previous_summary, known_facts, 0

    summary = _text(data.get("resumen"), 400) or previous_summary
    facts = data.get("hechos")
    if isinstance(facts, list):
        facts = list(dict.fromkeys(_text(f, 150) for f in facts if _text(f, 150)))[:config.MAX_FACTS]
    else:
        facts = known_facts
    return summary, facts, tokens
