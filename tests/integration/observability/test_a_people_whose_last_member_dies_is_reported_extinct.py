"""A faction whose last living member dies in a real kernel run is reported ``faction_extinct`` once, on that tick
(TCK-20261225-A-FACTION-WHOSE-LAST-MEMBER-DIES-IS-REPORTED-EXTINCT).

``frontier_living_world`` with all but one member of a person faction and of a wild one dead before tick 1, and all but two of a third (the control). The last one of each, and one of
the control's two, are held at hp 1 and hunger 100 until they starve (``max_hp`` raised, so the drain of 1 hp lands on every tick). ``wild_fauna`` is not in ``state.factions``.
"""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import SEED, WORLD, _set_entities

pytestmark = pytest.mark.integration

PERSONS, WILD, CONTROL = "merchant_league", "wild_fauna", "goblin_warband"
TICKS = 10


def _faction(body):
    return body.identity.properties.get("faction_id")


def _run(run_id: str):
    """The faction_extinct events with what the update of their tick held, the tick each starved body died on, and the final state hash."""
    from src.observability.event_extractor import EventExtractor
    from tools.test_architecture.rpg_gate_run import build_kernel

    kernel = build_kernel(WORLD, SEED, run_id)
    seen = []
    original = EventExtractor.extract

    def wrapped(prior, current, update, mode=None):
        events = original(prior, current, update) if mode is None else original(prior, current, update, mode)
        seen.extend((e, bool(update.faction_updates)) for e in events if e.event_type == "faction_extinct")
        return events

    EventExtractor.extract = staticmethod(wrapped)
    try:
        entities = dict(kernel.state.entities)
        starvers, died_at = [], {}
        for people, keep in ((PERSONS, 1), (WILD, 1), (CONTROL, 2)):
            members = sorted(eid for eid, e in entities.items() if _faction(e) == people)
            assert len(members) > keep, (people, members)
            starvers.append(members[0])
            for eid in members[keep:]:
                body = entities[eid]
                entities[eid] = replace(body, combat=replace(body.combat, hp=0, alive=False))
        _set_entities(kernel, entities)
        for _ in range(TICKS):
            entities = dict(kernel.state.entities)
            for eid in starvers:
                body = entities.get(eid)
                if body is not None and body.combat.alive:
                    entities[eid] = replace(body, combat=replace(body.combat, hp=1, max_hp=100_000), biological=replace(body.biological, hunger=100.0))
            _set_entities(kernel, entities)
            kernel.tick_once()
            for eid in starvers:
                if eid not in died_at and not kernel.state.entities[eid].combat.alive:
                    died_at[eid] = kernel.state.tick
        outcome = kernel.shutdown()
    finally:
        EventExtractor.extract = staticmethod(original)
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)
    return seen, [died_at.get(eid) for eid in starvers], outcome.final_hash


def test_the_last_death_of_a_faction_is_reported_once_and_changes_nothing(monkeypatch):
    seen, (person_died, wild_died, control_died), final_hash = _run("faction_extinct_real_run")

    assert person_died and wild_died and control_died, "the starved bodies must die within the window"
    by_faction = {e.payload["faction_id"]: (e, had_faction_update) for e, had_faction_update in seen}
    assert len(seen) == len(by_faction), [e.payload for e, _ in seen]
    assert CONTROL not in by_faction, "one goblin still lives"
    for people, tick in ((PERSONS, person_died), (WILD, wild_died)):
        event, had_faction_update = by_faction[people]
        assert event.tick == tick and event.payload["last_death_tick"] == tick
        assert not had_faction_update, "the case the old gate on faction_updates missed"

    from src.observability import event_extractor
    monkeypatch.setattr(event_extractor, "faction_extinct_events", lambda ctx: [])
    silent, _, silent_hash = _run("faction_extinct_real_run_silent")
    assert silent == [] and silent_hash == final_hash
