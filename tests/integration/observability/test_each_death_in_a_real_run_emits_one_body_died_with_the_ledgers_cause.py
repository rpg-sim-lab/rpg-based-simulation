"""Every death in a real kernel run emits exactly one ``body_died``, with the run ledger's cause (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER,
rpg-planner's review of #1102: no producer fills ``entities_remove``, so ``demographic_mortality`` never fires; bodies die in place).

A real ``build_kernel`` run with ``EventExtractor.extract`` wrapped to keep what it returns. Two bodies are held at hp 1 and hunger 100 (they starve); any natural death in the
window counts too (bodies that run out of hp without a recorded lethal event stay alive, so the test does not zero hp by hand). The test compares the events with the ledger's tally of deaths, per kind group and cause.
"""
from __future__ import annotations

import shutil
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import SEED, WORLD, _set_entities

pytestmark = pytest.mark.integration


def test_each_death_has_one_body_died_event_with_the_ledgers_cause():
    from src.observability.event_extractor import EventExtractor
    from src.observability.run_ledger import RunLedger
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_id = "body_died_real_run"
    kernel = build_kernel(WORLD, SEED, run_id)
    seen = []
    original = EventExtractor.extract

    def wrapped(prior, current, update, mode=None):
        events = original(prior, current, update) if mode is None else original(prior, current, update, mode)
        seen.extend(e for e in events if e.event_type == "body_died")
        return events

    EventExtractor.extract = staticmethod(wrapped)
    try:
        living = [e for e in kernel.state.entities.values() if e.combat.alive]
        starvers = {living[0].id, living[1].id}
        for n in range(1, 61):
            entities = dict(kernel.state.entities)
            for eid in starvers:
                body = entities.get(eid)
                if body is not None and body.combat.alive:
                    entities[eid] = replace(body, combat=replace(body.combat, hp=min(body.combat.hp, 1)), biological=replace(body.biological, hunger=100.0))
            _set_entities(kernel, entities)
            kernel.tick_once()
        ledger = dict(RunLedger._deaths)
    finally:
        EventExtractor.extract = staticmethod(original)
        kernel.shutdown()
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)

    ids = [e.entity_id for e in seen]
    assert len(ids) == len(set(ids)), "a body died twice in the event stream"
    assert starvers <= set(ids), (starvers, ids)
    assert {c for c in {e.payload['cause'] for e in seen if e.entity_id in starvers}} == {'STARVATION'}
    by_events = Counter(f"{e.payload['kind_group']}|{e.payload['cause']}" for e in seen)
    assert dict(by_events) == ledger, (dict(by_events), ledger)
