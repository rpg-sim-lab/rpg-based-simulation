"""Birth and mortality payloads, meal and hunger-stage events, and the starving-run milestone (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.birth_gift import BirthGift
from src.core.death_cause import DeathCause, DeathRecord
from src.core.need_lines import STARVING_LINE, WEAKENED_LINE
from src.core.spawn_source import SpawnKind, SpawnSource
from src.observability import run_ledger, starvation_watch
from src.observability.config import ObservabilityMode
from src.observability.event_shapers import WorldDynamicsShaper
from src.observability.extraction import lifecycle as lifecycle_extraction
from src.observability.extraction.hunger import hunger_events
from src.observability.lifecycle_payloads import birth_payload, mortality_payload
from src.observability.run_ledger import RunLedger
from src.observability.starvation_watch import WatchSettings


def _ent(eid=1, kind="orc", hunger=50.0, hp=100, alive=True, death_record=None, passive=None):
    return SimpleNamespace(
        id=eid, kind=kind, navigation=SimpleNamespace(position=(0, 0)), combat=SimpleNamespace(alive=alive, hp=hp), biological=SimpleNamespace(hunger=hunger),
        lifecycle=SimpleNamespace(death_record=death_record, passive_death_cause=passive),
        cognition=SimpleNamespace(memory=SimpleNamespace(spatial=SimpleNamespace(swept_cells={}))),
    )


def test_a_birth_carries_its_declared_source_and_an_unsourced_add_says_so():
    born = birth_payload(_ent(), SpawnSource(kind=SpawnKind.BIRTH, parent_ids=(3, 4)))
    assert born == {"kind": "orc", "talent": None, "traits": [], "source": "BIRTH", "parent_ids": [3, 4], "rule_kind": None, "rule_id": None, "source_corpse_id": None}
    gifted = _ent()
    gifted.lifecycle.birth_gift = BirthGift("gifted")
    assert birth_payload(gifted, None)["talent"] == "gifted"  # every arrival names it, not only a birth
    gifted.lifecycle.birth_gift = BirthGift("gifted", ("strong_arms", "big_frame"))
    assert birth_payload(gifted, None)["traits"] == ["strong_arms", "big_frame"]
    arrival = birth_payload(_ent(), SpawnSource(kind=SpawnKind.AUTHORED_ARRIVAL, rule_kind="camp", rule_id="r1"))
    assert arrival["source"] == "AUTHORED_ARRIVAL" and (arrival["rule_kind"], arrival["rule_id"]) == ("camp", "r1")
    risen = birth_payload(_ent(), SpawnSource(kind=SpawnKind.RISEN, source_corpse_id=9, original_entity_id=2))
    assert risen["source"] == "RISEN" and risen["source_corpse_id"] == 9
    assert birth_payload(_ent(), None)["source"] == "unsourced"


def test_a_death_carries_the_typed_cause_the_resolver_wrote():
    record = DeathRecord(cause=DeathCause.STARVATION, tick=5, last_attacker_id=None, hazard_kind=None)
    assert mortality_payload(_ent(death_record=record)) == {"kind": "orc", "cause": DeathCause.STARVATION.value, "last_attacker_id": None, "hazard_kind": None}
    assert mortality_payload(_ent(passive=SimpleNamespace(value="starvation")))["cause"] == "starvation"  # no record: the passive cause the writer stamped
    assert mortality_payload(_ent())["cause"] == "unknown"


def test_the_live_shaper_and_the_rollback_path_emit_the_same_payloads(monkeypatch):
    monkeypatch.setattr("src.observability.shapers.world_dynamics.occupation_of", lambda e: "villager")
    prior = SimpleNamespace(tick=9, entities={7: _ent(7, death_record=DeathRecord(cause=DeathCause.STARVATION, tick=3))}, regions={})
    source = SpawnSource(kind=SpawnKind.BIRTH, parent_ids=(1, 2))
    update = SimpleNamespace(entities_remove=[7], entities_add=[_ent(8)], entity_spawn_sources={8: source}, entity_updates={})
    live = {e.event_type: e.payload for e in WorldDynamicsShaper().shape(prior, update, 10, ObservabilityMode.DEBUG) if e.event_type in ("demographic_birth", "demographic_mortality")}
    ctx = SimpleNamespace(tick=10, now=0.0, update=update, push_shapers_phase2_active=False)
    rollback = {e.event_type: e.payload for e in lifecycle_extraction.despawn_events(ctx, 7, prior.entities[7]) + lifecycle_extraction.spawn_events(ctx, 8, _ent(8))
                if e.event_type in ("demographic_birth", "demographic_mortality")}
    assert live == rollback and live["demographic_birth"]["source"] == "BIRTH" and live["demographic_mortality"]["cause"] == DeathCause.STARVATION.value


@pytest.fixture
def watch():
    starvation_watch.set_current_watch(WatchSettings(stuck_ticks=8, meal_min_drop=1.0))
    yield
    starvation_watch.set_current_watch(None)


def _ctx(results=None):
    return SimpleNamespace(tick=4, update=SimpleNamespace(entity_updates={1: SimpleNamespace(intent_results=[SimpleNamespace(accepted=a, source_kind=s) for s, a in (results or [])]) }))


def _kinds(events):
    return [e.event_type for e in events]


def test_a_meal_and_the_stage_crossings_are_events(watch, monkeypatch):
    monkeypatch.setattr("src.observability.extraction.hunger.kind_group", lambda e: "orcs")
    meal = hunger_events(_ctx(), 1, _ent(hunger=40.0), _ent(hunger=60.0))
    assert _kinds(meal) == ["meal_eaten"] and meal[0].payload["drop"] == 20.0 and meal[0].payload["kind_group"] == "orcs"
    assert _kinds(hunger_events(_ctx(), 1, _ent(hunger=WEAKENED_LINE), _ent(hunger=WEAKENED_LINE - 1))) == ["hunger_weakened_entered"]
    assert _kinds(hunger_events(_ctx(), 1, _ent(hunger=STARVING_LINE), _ent(hunger=STARVING_LINE - 1))) == ["hunger_starving_entered"]
    assert hunger_events(_ctx(), 1, _ent(hunger=100.0), _ent(hunger=100.0)) == []  # a body pinned at max hunger emits no change event: the milestone and V9 see it
    assert hunger_events(_ctx(), 1, _ent(hunger=10.0, alive=False), _ent(hunger=60.0)) == []


def test_a_tiny_drop_is_a_meal_only_through_a_food_source(watch, monkeypatch):
    monkeypatch.setattr("src.observability.extraction.hunger.kind_group", lambda e: "orcs")
    tiny = (_ent(hunger=59.5), _ent(hunger=60.0))
    assert hunger_events(_ctx([("SHOP_BUY", True)]), 1, *tiny) == []
    assert _kinds(hunger_events(_ctx([("NODE", True)]), 1, *tiny)) == ["meal_eaten"]


def test_a_stand_in_entity_with_no_real_hunger_number_emits_nothing(watch):
    stand_in = SimpleNamespace(combat=SimpleNamespace(alive=True, hp=1), biological=SimpleNamespace(hunger=object()))
    assert hunger_events(_ctx(), 1, stand_in, _ent(hunger=10.0)) == []


def test_no_watch_settings_means_no_hunger_events():
    starvation_watch.set_current_watch(None)
    assert hunger_events(_ctx(), 1, _ent(hunger=10.0), _ent(hunger=90.0)) == []


def test_a_starving_run_emits_milestones_at_a_quarter_of_k_and_at_each_multiple(monkeypatch):
    monkeypatch.setattr(run_ledger, "kind_group", lambda e: "orcs")
    RunLedger.reset_run_state()
    RunLedger.configure(True, WatchSettings(stuck_ticks=8, meal_min_drop=1.0))
    prior = SimpleNamespace(tick=0, entities={1: _ent(hunger=100.0)})
    seen = []
    for n in range(1, 20):
        current = SimpleNamespace(tick=n, entities={1: _ent(hunger=100.0)})
        for e in RunLedger._count_starving(prior, current, SimpleNamespace(entity_updates={})):
            seen.append((e.event_type, e.payload["ticks_at_starving_line"], e.entity_id))
        prior = current
    assert seen == [("starving_ticks_milestone", t, 1) for t in (2, 8, 16)]
    RunLedger.reset_run_state()


def test_removing_a_body_that_already_died_in_place_adds_no_second_mortality_event(monkeypatch):
    """body_died reported the death when it happened; a later entities_remove of the corpse-body must not score a demographic_mortality on top (live shaper and rollback path)."""
    monkeypatch.setattr("src.observability.shapers.world_dynamics.occupation_of", lambda e: "villager")
    prior = SimpleNamespace(tick=9, entities={7: _ent(7, alive=False, death_record=DeathRecord(cause=DeathCause.STARVATION, tick=3)), 9: _ent(9)}, regions={})
    update = SimpleNamespace(entities_remove=[7, 9], entities_add=[], entity_spawn_sources={}, entity_updates={})
    live = [e for e in WorldDynamicsShaper().shape(prior, update, 10, ObservabilityMode.DEBUG) if e.event_type == "demographic_mortality"]
    assert [e.entity_id for e in live] == [9]  # the dead one is skipped, the living one removed is reported
    ctx = SimpleNamespace(tick=10, now=0.0, update=update, push_shapers_phase2_active=False)
    rollback = [e for eid in (7, 9) for e in lifecycle_extraction.despawn_events(ctx, eid, prior.entities[eid]) if e.event_type == "demographic_mortality"]
    assert [e.entity_id for e in rollback] == [9] and rollback[0].payload == live[0].payload
