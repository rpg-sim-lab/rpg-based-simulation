"""``wound_healed`` is a wound gone from a living body's list (TCK-20270102-WOUNDS-HEAL-IN-KINDS).

Not named ``test_event_extractor_*``: those modules are what the extractor's pinned unit corpus records."""
from dataclasses import replace

from src.core.state import AuthoritativeState, WoundState
from src.observability.event_extractor import EventExtractor
from tests.helpers.entities import make_entity


def test_a_body_that_died_does_not_heal_its_wounds():
    wound = WoundState(id="w1", kind="cut", severity=0.5, tick_inflicted=1)
    body = make_entity(1, hp=100, max_hp=100)
    wounded = replace(body, combat=replace(body.combat, wounds=[wound]))
    dead = replace(wounded, combat=replace(wounded.combat, wounds=[], alive=False, hp=0))

    events = EventExtractor().extract(
        AuthoritativeState(tick=2, seed=1, entities={1: wounded}), AuthoritativeState(tick=3, seed=1, entities={1: dead}), None, mode=None)

    assert not [e for e in events if e.event_type == "wound_healed"]
