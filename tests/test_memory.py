import json

from brinco.behavior.mood import PetState, base_state, mood_from_affinity
from brinco.memory import Memory, MemoryStore


def test_save_and_load_roundtrip(tmp_path):
    store = MemoryStore(tmp_path / "memory.json", legacy_path=None)
    memory = Memory(affinity=77, summary="charlamos de gatos", facts=["le gustan los gatos"])
    memory.add_reminder("tomar agua", 5)
    store.save(memory)

    loaded = store.load()
    assert loaded.affinity == 77
    assert loaded.facts == ["le gustan los gatos"]
    assert loaded.reminders[0].text == "tomar agua"


def test_corrupt_file_starts_fresh(tmp_path):
    path = tmp_path / "memory.json"
    path.write_text("{no es json", encoding="utf-8")
    assert MemoryStore(path, legacy_path=None).load().affinity == 50


def test_imports_legacy_electron_memory(tmp_path):
    legacy = tmp_path / "memoria.json"
    legacy.write_text(json.dumps({
        "afinidad": 91, "resumen": "viejo", "hechos": ["se llama Bra"],
        "recordatorios": [{"id": "x", "texto": "llamar", "dispararEnMs": 123, "creadoEnMs": 1}],
    }), encoding="utf-8")
    store = MemoryStore(tmp_path / "new" / "memory.json", legacy_path=legacy)

    memory = store.load()
    assert memory.affinity == 91 and memory.summary == "viejo"
    assert memory.reminders[0].text == "llamar"
    assert store.path.exists()   # quedó guardada en el formato nuevo


def test_due_reminders_are_removed():
    memory = Memory()
    memory.add_reminder("ya", 0)
    memory.add_reminder("después", 60)
    due = memory.pop_due_reminders()
    assert [r.text for r in due] == ["ya"]
    assert [r.text for r in memory.reminders] == ["después"]


def test_affinity_is_clamped_on_load():
    assert Memory.from_dict({"affinity": 500}).affinity == 100


def test_mood_priorities():
    assert mood_from_affinity(90) == PetState.EUPHORIC
    assert mood_from_affinity(50) == PetState.HAPPY
    assert mood_from_affinity(20) == PetState.SAD
    assert mood_from_affinity(10) == PetState.OBSESSIVE
    assert mood_from_affinity(0) == PetState.ANGRY
    assert base_state(90, sleeping=True, desperate=True) == PetState.DESPERATE
    assert base_state(90, sleeping=True, desperate=False) == PetState.SLEEPING
