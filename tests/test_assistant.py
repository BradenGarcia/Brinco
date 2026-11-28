from unittest.mock import patch

from brinco.ai import assistant, prompts
from brinco.ai.groq_client import AIError, Completion
from brinco.ai.prompts import Context
from brinco.behavior.mood import PetState


def test_extract_json_with_code_fences():
    assert assistant.extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert assistant.extract_json('blabla {"a": 2} fin') == {"a": 2}


def test_parse_reply_filters_unknown_actions():
    reply = assistant.parse_reply({
        "respuesta": "Listo",
        "emocion": "euforico",
        "acciones": ["calculadora", "rm -rf /", "youtube"],   # youtube es búsqueda, no acción
        "cerrar": ["notas", "explorador"],                     # explorador no se puede cerrar
        "recordatorio": {"texto": "tomar agua", "minutos": 99999},
        "busqueda": {"sitio": "youtube", "consulta": "gatos"},
        "afinidad": 99,
        "recordar": "Se llama Braden",
        "clima": "Lima",
        "quiereExtenderse": True,
    })
    assert reply.ok and reply.text == "Listo"
    assert reply.emotion == PetState.EUPHORIC
    assert reply.actions == ["calculadora"]
    assert reply.close == ["notas"]
    assert reply.reminder == ("tomar agua", 10080)
    assert reply.search == ("youtube", "gatos")
    assert reply.wants_to_extend is True
    assert reply.affinity == 5                     # la IA no puede mover la afinidad de golpe
    assert reply.remember == "Se llama Braden" and reply.weather_city == "Lima"


def test_parse_reply_defaults_on_garbage():
    reply = assistant.parse_reply({"emocion": "zombie", "busqueda": {"sitio": "evil.com"},
                                   "recordatorio": {"texto": "", "minutos": 5}})
    assert reply.text == "No supe qué decir."
    assert reply.emotion == PetState.HAPPY
    assert reply.search is None and reply.reminder is None
    assert reply.actions == [] and reply.close == []


CTX = Context()


def test_converse_returns_error_reply_when_api_fails():
    with patch.object(assistant, "chat", side_effect=AIError("Mi clave no sirve.", 401)):
        reply = assistant.converse("hola", [], CTX)
    assert not reply.ok and reply.text == "Mi clave no sirve." and reply.emotion == PetState.SAD


def test_converse_uses_plain_text_when_model_skips_json():
    error = AIError("x", 400, failed_text="Es 888, fácil.")
    with patch.object(assistant, "chat", side_effect=error):
        reply = assistant.converse("37*24", [], CTX)
    assert reply.ok and reply.text == "Es 888, fácil."


def test_converse_handles_invalid_json():
    with patch.object(assistant, "chat", return_value=Completion("esto no es json", 10)):
        reply = assistant.converse("hola", [], CTX)
    assert not reply.ok


def test_converse_counts_tokens():
    raw = '{"respuesta": "hola", "emocion": "feliz"}'
    with patch.object(assistant, "chat", return_value=Completion(raw, 1234)):
        assert assistant.converse("hola", [], CTX).tokens == 1234


def test_react_to_event_validates_values():
    raw = '{"respuesta": "¡Ey!", "emocion": "enojado", "animo": -9, "afinidad": "-2"}'
    with patch.object(assistant, "chat", return_value=Completion(raw, 300)):
        reaction, tokens, limited = assistant.react_to_event("te lanzó", CTX)
    assert reaction.emotion == PetState.ANGRY and reaction.valence == -0.5 and reaction.affinity == -2
    assert tokens == 300 and not limited


def test_react_to_event_reports_rate_limit():
    with patch.object(assistant, "chat", side_effect=AIError("x", 429)):
        assert assistant.react_to_event("te lanzó", CTX) == (None, 0, True)


def test_summarize_keeps_previous_on_error():
    with patch.object(assistant, "chat", side_effect=AIError("x")):
        result = assistant.summarize("viejo", ["a"], [{"role": "user", "content": "hola"}])
    assert result == ("viejo", ["a"], 0)


def test_fun_facts_batch():
    raw = '{"datos": ["Los gatos ronronean.", "", "El sol es una estrella."]}'
    with patch.object(assistant, "chat", return_value=Completion(raw, 200)):
        assert assistant.fun_facts([]) == (["Los gatos ronronean.", "El sol es una estrella."], 200)


def test_chat_prompt_has_context_and_examples():
    ctx = Context(affinity=90, mood="contenta", app="Code", title="pet.py", facts=["Se llama Braden"])
    prompt = prompts.chat_prompt(ctx)
    for expected in ("Code", "pet.py", "Se llama Braden", "adoras", "EJEMPLOS", "calculadora"):
        assert expected in prompt
