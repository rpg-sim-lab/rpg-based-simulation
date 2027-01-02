"""A checkpoint from before wounds healed loads: its wounds take a kind from the data and have healed nothing (TCK-20270102-WOUNDS-HEAL-IN-KINDS).

The old file is written by this build in the old shape: the old field lists of ``WoundState`` and ``ScarState``."""
import dataclasses

import pytest

from src.content.wound_kinds import row_of
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ScarState, WoundState
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.checkpoint_fields import fill_missing_fields
from src.engine.checkpoint_schema import (
    check_schema,
    class_key,
    dump_with_schema,
    load_payload,
)

OLD_WOUND_FIELDS = ["id", "kind", "severity", "tick_inflicted", "atk_penalty", "def_penalty", "speed_penalty", "max_hp_penalty", "healed", "scar_created"]


def _state(wounds=(), scars=()) -> AuthoritativeState:
    body = V2EntityBuilder(1).kind("hero").location(1.0, 1.0).build()
    body = dataclasses.replace(body, combat=dataclasses.replace(body.combat, wounds=list(wounds), scars=list(scars)))
    return AuthoritativeState(tick=3, seed=7, entities={1: body})


def _old_load(monkeypatch, state) -> AuthoritativeState:
    """``state`` written as a build wrote it before this change, then loaded by this one."""
    scar_fields = [f.name for f in dataclasses.fields(ScarState) if f.name != "max_hp_penalty"]
    with monkeypatch.context() as m:
        m.setattr(WoundState, "__getstate__", lambda self: [False if n in ("healed", "scar_created") else getattr(self, n) for n in OLD_WOUND_FIELDS])
        m.setattr(ScarState, "__getstate__", lambda self: [getattr(self, n) for n in scar_fields])
        payload, schema = dump_with_schema(state)
    schema = {k: list(v) for k, v in schema.items()}
    schema[class_key(WoundState)] = OLD_WOUND_FIELDS
    schema[class_key(ScarState)] = scar_fields
    check_schema(schema)
    return fill_missing_fields(load_payload(payload, schema))


@pytest.mark.parametrize("word,severity,kind", [("PIERCE", 0.3, "cut"), ("CRUSH", 0.9, "deep_wound"), ("SLASH", 0.2, "cut")],
                         ids=["a_light_one", "a_heavy_one", "below_the_smallest_share"])
def test_an_old_wound_takes_its_kind_from_the_data_and_has_healed_nothing(monkeypatch, word, severity, kind):
    old = WoundState(id="w1", kind=word, severity=severity, tick_inflicted=2, atk_penalty=3, def_penalty=1, speed_penalty=1, max_hp_penalty=4)

    wound = _old_load(monkeypatch, _state([old])).entities[1].combat.wounds[0]

    assert wound == dataclasses.replace(old, kind=kind, healed_ticks=0)


def test_an_old_scar_takes_nothing_from_the_largest_health_and_the_save_hashes_as_one_written_today(monkeypatch):
    wound = WoundState(id="w1", kind="cut", severity=0.3, tick_inflicted=2)
    scar = ScarState(id="s1", wound_kind="SLASH", tick_created=1, atk_penalty=2.0)

    loaded = _old_load(monkeypatch, _state([wound], [scar]))

    assert loaded.entities[1].combat.scars[0].max_hp_penalty == 0.0
    assert CanonicalStateHasher.get_hash(loaded) == CanonicalStateHasher.get_hash(_state([wound], [scar]))


def test_a_round_trip_keeps_how_far_a_wound_has_healed_and_the_hash_covers_it():
    wound = WoundState(id="w1", kind="cut", severity=0.3, tick_inflicted=2, healed_ticks=100)
    payload, schema = dump_with_schema(_state([wound]))
    check_schema(schema)

    loaded = fill_missing_fields(load_payload(payload, schema))

    assert loaded.entities[1].combat.wounds[0].healed_ticks == 100
    assert CanonicalStateHasher.get_hash(loaded) != CanonicalStateHasher.get_hash(_state([dataclasses.replace(wound, healed_ticks=0)]))


def test_a_kind_the_data_no_longer_has_reads_as_the_default_row():
    assert row_of("PIERCE").id == "cut"
    assert row_of("bruise").id == "bruise"
