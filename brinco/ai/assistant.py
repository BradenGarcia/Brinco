"""Funciones de alto nivel para hablar con la IA.

- converse():   charla normal o por iniciativa propia.
- summarize():  actualiza la memoria de largo plazo.
- fun_fact():   pide un dato curioso.

Todo lo que devuelve el modelo se valida contra listas cerradas antes de usarse.
"""
import json
import logging
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from brinco.actions import CLOSABLE, OPENABLE, SEARCH_SITES
from brinco.ai import prompts
from brinco.ai.groq_client import AIError, chat
from brinco.behavior.mood import AI_EMOTIONS, PetState

log = logging.getLogger(__name__)


@dataclass
class Reply:
    """Respuesta ya validada del modelo."""
    ok: bool
    text: str
    emotion: PetState = PetState.HAPPY
    actions: List[str] = field(default_factory=list)
    close: List[str] = field(default_factory=list)
    reminder: Optional[Tuple[str, int]] = None   # (texto, minutos)
    search: Optional[Tuple[str, str]] = None     # (sitio, consulta)
    wants_to_extend: bool = False

    @classmethod
    def error(cls, message: str) -> "Reply":
        return cls(ok=False, text=message, emotion=PetState.SAD)


def extract_json(text: str) -> dict:
    """Saca el objeto JSON aunque venga envuelto en ``` o con texto alrededor."""
    clean = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.IGNORECASE).strip()
    start, end = clean.find("{"), clean.rfind("}")
    if start != -1 and end != -1:
        clean = clean[start:end + 1]
    return json.loads(clean)


def parse_reply(data: dict) -> Reply:
    """Convierte el JSON del modelo en un Reply seguro (filtra todo lo inválido)."""
    text = data.get("respuesta")
    text = text.strip()[:400] if isinstance(text, str) else "No supe qué decir."

    emotion_values = [e.value for e in AI_EMOTIONS]
    emotion = PetState(data["emocion"]) if data.get("emocion") in emotion_values else PetState.HAPPY

    def names_in(key, allowed):
        raw = data.get(key)
        return [n for n in raw if n in allowed] if isinstance(raw, list) else []

    reminder = None
    raw = data.get("recordatorio")
    if isinstance(raw, dict):
        reminder_text = raw.get("texto").strip()[:120] if isinstance(raw.get("texto"), str) else ""
        minutes = raw.get("minutos")
        if isinstance(minutes, (int, float)) and not isinstance(minutes, bool):
            minutes = min(max(round(minutes), 1), 10080)   # entre 1 minuto y 1 semana
            if reminder_text:
                reminder = (reminder_text, minutes)

    search = None
    raw = data.get("busqueda")
    if isinstance(raw, dict) and raw.get("sitio") in SEARCH_SITES:
        query = raw.get("consulta") if isinstance(raw.get("consulta"), str) else ""
        search = (raw["sitio"], query.strip()[:200])

    return Reply(
        ok=True,
        text=text,
        emotion=emotion,
        actions=names_in("acciones", OPENABLE),
        close=names_in("cerrar", CLOSABLE),
        reminder=reminder,
        search=search,
        wants_to_extend=data.get("quiereExtenderse") is True,
    )


def converse(message: str, history: list, affinity: int, summary: str = "",
             facts: list = None, active_app: str = None,
             autonomous: bool = False, allow_long: bool = False) -> Reply:
    system = prompts.personality_prompt(affinity, summary, facts, active_app, autonomous, allow_long)
    user_text = message or (prompts.AUTONOMOUS_USER_MESSAGE if autonomous else "")
    messages = [{"role": "system", "content": system}, *history, {"role": "user", "content": user_text}]
    try:
        raw = chat(messages, temperature=0.85, max_tokens=320 if allow_long else 180, json_mode=True)
        return parse_reply(extract_json(raw))
    except AIError as error:
        return Reply.error(str(error))
    except (ValueError, AttributeError) as error:
        log.error("Respuesta del modelo inválida: %s", error)
        return Reply.error("Se me nubló la cabeza.")


def summarize(previous_summary: str, known_facts: list, exchanges: list):
    """Devuelve (resumen, hechos) actualizados, o los mismos si algo falla."""
    if not exchanges:
        return previous_summary, known_facts
    conversation = "\n".join(
        f"{'Usuario' if m['role'] == 'user' else 'Brinco'}: {m['content']}" for m in exchanges)
    prompt = prompts.summary_prompt(previous_summary, known_facts, conversation)
    try:
        data = extract_json(chat([{"role": "user", "content": prompt}],
                                 temperature=0.3, max_tokens=220, json_mode=True))
    except (AIError, ValueError) as error:
        log.error("No se pudo resumir: %s", error)
        return previous_summary, known_facts

    summary = data.get("resumen")
    summary = summary.strip()[:300] if isinstance(summary, str) and summary.strip() else previous_summary
    facts = data.get("hechos")
    facts = [f for f in facts if isinstance(f, str) and f.strip()][:8] if isinstance(facts, list) else known_facts
    return summary, facts


def fun_fact(avoid: list) -> Optional[str]:
    """Un dato curioso breve, o None si la IA no está disponible."""
    try:
        text = chat([{"role": "user", "content": prompts.fun_fact_prompt(avoid)}],
                    temperature=0.9, max_tokens=60, timeout=10)
    except AIError:
        return None
    text = text.strip()[:200]
    return text or None
