from unittest.mock import patch

import pytest

from brinco.ai import assistant
from brinco.ai.groq_client import AIError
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
        "quiereExtenderse": True,
    })
    assert reply.ok and reply.text == "Listo"
    assert reply.emotion == PetState.EUPHORIC
    assert reply.actions == ["calculadora"]
    assert reply.close == ["notas"]
    assert reply.reminder == ("tomar agua", 10080)
    assert reply.search == ("youtube", "gatos")
    assert reply.wants_to_extend is True


def test_parse_reply_defaults_on_garbage():
    reply = assistant.parse_reply({"emocion": "zombie", "busqueda": {"sitio": "evil.com"},
                                   "recordatorio": {"texto": "", "minutos": 5}})
    assert reply.text == "No supe qué decir."
    assert reply.emotion == PetState.HAPPY
    assert reply.search is None and reply.reminder is None
    assert reply.actions == [] and reply.close == []


def test_converse_returns_error_reply_when_api_fails():
    with patch.object(assistant, "chat", side_effect=AIError("Mi clave no sirve.")):
        reply = assistant.converse("hola", [], 50)
    assert not reply.ok and reply.text == "Mi clave no sirve." and reply.emotion == PetState.SAD


def test_converse_handles_invalid_json():
    with patch.object(assistant, "chat", return_value="esto no es json"):
        reply = assistant.converse("hola", [], 50)
    assert not reply.ok


def test_summarize_keeps_previous_on_error():
    with patch.object(assistant, "chat", side_effect=AIError("x")):
        assert assistant.summarize("viejo", ["a"], [{"role": "user", "content": "hola"}]) == ("viejo", ["a"])


@pytest.mark.parametrize("raw,expected", [("  Los gatos ronronean.  ", "Los gatos ronronean."), ("", None)])
def test_fun_fact(raw, expected):
    with patch.object(assistant, "chat", return_value=raw):
        assert assistant.fun_fact([]) == expected
