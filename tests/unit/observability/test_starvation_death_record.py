"""M0 gate H6: a starvation death writes one typed record of the food ways the subject's pull judged open and in reach, and the ways it tried.

Staged on single states and updates (the recorder is a pure observer), plus one run through EventExtractor for the live header, the tally and
the OFF mode. Ways are asserted by kind, never by number.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.ai.goals.ways import WayKind, true_ways_in_reach, ways_in_reach
from src.core.cognition import KnownPlace, PlaceSign, SpatialMemory
from src.core.enums import PassiveDeathCause
from src.core.inventory import ItemStack
from src.core.state import ResourceNodeState
from src.engine.known_places import with_known_places
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.event_extractor import EventExtractor
from src.observability.event_recorder import extract_events
from src.engine.cadence import SystemCadence, should_run
from src.observability.starvation_record import (CHANNEL_LIVE_EVENT, CHANNEL_TALLY_EVENT, RECORD_EVENT, StarvationRecorder, _judged_ways)
from tests.helpers.scenario import compile_world

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
WHO = 2
HUNGRY = ESCALATION_ONSET * HUNGER_LINE + 5.0
SAMPLE_TICK = 10 * 7 - WHO % 10  # a strategic re-decision tick for this subject at the default cadence: (tick + id) % 10 == 0


def _reset():
    """Clear the recorder and give it what the kernel gives it (the engine values observability may not import)."""
    StarvationRecorder.reset_run_state()
    StarvationRecorder.configure(SystemCadence.model_fields["strategic_intelligence"].default, ESCALATION_ONSET * HUNGER_LINE, should_run)


@pytest.fixture(autouse=True)
def _clean():
    _reset()
    EventExtractor.reset_run_state()
    yield
    _reset()


def _world(carry=(), species=None, hunger=HUNGRY):
    state = compile_world(WORLD_ID)
    e = state.entities[WHO]
    props = dict(e.identity.properties)
    e = replace(e, kind=species or e.kind, biological=replace(e.biological, hunger=hunger, sleep_debt=0.0), identity=replace(e.identity, properties=props),
                inventory=replace(e.inventory, items=[ItemStack(item_id=i, quantity=1) for i in carry]))
    object.__setattr__(state, "entities", {WHO: e})
    object.__setattr__(state, "buildings", {})
    object.__setattr__(state, "resource_nodes", {})
    object.__setattr__(state, "corpses", {})
    return state


def _at_tick(state, tick):
    object.__setattr__(state, "tick", tick)
    return state


def _dying(state, tick):
    """The state after the fatal tick: the writer stamped the typed cause."""
    e = state.entities[WHO]
    dead = replace(e, lifecycle=replace(e.lifecycle, passive_death_cause=PassiveDeathCause.STARVATION, passive_death_cause_tick=tick))
    cur = replace(state, tick=tick)
    object.__setattr__(cur, "entities", {WHO: dead})
    return cur


def _update(*results):
    return SimpleNamespace(entity_updates={WHO: SimpleNamespace(intent_results=list(results))})


def _result(source_kind, accepted=False, source_id="x"):
    return SimpleNamespace(source_kind=source_kind, accepted=accepted, source_id=source_id)


def _records(events):
    return [e for e in events if e.event_type == RECORD_EVENT]


def test_a_death_with_an_untried_way_in_reach_is_recorded_as_untried():
    prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    assert WayKind.CARRIED_FOOD in ways_in_reach(prior.entities[WHO], prior)
    StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))  # the re-decision tick: the pull judges its ways
    events = StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update())
    (rec,) = _records(events)
    assert rec.payload["entity_id"] == WHO and rec.payload["cause_tick"] == SAMPLE_TICK + 3
    assert "CARRIED_FOOD" in rec.payload["ways_open_in_reach_union"]
    assert rec.payload["ways_attempted"] == []


def test_a_death_with_every_way_tried_has_nothing_untried():
    prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))
    StarvationRecorder.observe(prior, prior, _update(_result("CARRIED_FOOD", accepted=False)))  # tried, rejected
    (rec,) = _records(StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update()))
    assert rec.payload["ways_attempted"] == ["CARRIED_FOOD"]
    assert set(rec.payload["ways_open_in_reach_union"]) <= set(rec.payload["ways_attempted"])


def test_the_union_keeps_a_way_that_was_open_on_an_earlier_decision_but_not_at_death():
    early = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    StarvationRecorder.observe(early, early, SimpleNamespace(entity_updates={}))
    later = _at_tick(_world(carry=[]), SAMPLE_TICK + 10)  # the food is gone by the next decision
    (rec,) = _records(StarvationRecorder.observe(later, _dying(later, SAMPLE_TICK + 13), _update()))
    assert "CARRIED_FOOD" in rec.payload["ways_open_in_reach_union"]
    assert "CARRIED_FOOD" not in rec.payload["ways_in_reach_at_death"]


def test_a_meal_resets_the_trail():
    prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))
    ate = replace(prior.entities[WHO], biological=replace(prior.entities[WHO].biological, hunger=HUNGRY - 30.0))
    after = replace(prior, tick=SAMPLE_TICK + 1)
    object.__setattr__(after, "entities", {WHO: ate})
    StarvationRecorder.observe(prior, after, _update(_result("CARRIED_FOOD", accepted=True)))
    later = _at_tick(_world(carry=[]), SAMPLE_TICK + 20)
    (rec,) = _records(StarvationRecorder.observe(later, _dying(later, SAMPLE_TICK + 23), _update()))
    assert rec.payload["ways_open_in_reach_union"] == [] and rec.payload["ways_attempted"] == []
    assert rec.payload["last_meal_tick"] == SAMPLE_TICK + 1


def test_a_diet_restricted_kind_lists_only_its_ways():
    wolf = _at_tick(_world(carry=["travel_ration"], species="wolf"), SAMPLE_TICK)
    assert WayKind.CARRIED_FOOD not in ways_in_reach(wolf.entities[WHO], wolf), "a meat-only body cannot eat a prepared ration"
    person = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    assert WayKind.CARRIED_FOOD in ways_in_reach(person.entities[WHO], person)


def test_exactly_one_record_per_death():
    prior = _at_tick(_world(), SAMPLE_TICK)
    cur = _dying(prior, SAMPLE_TICK + 3)
    first = _records(StarvationRecorder.observe(prior, cur, _update()))
    again = _records(StarvationRecorder.observe(prior, cur, _update()))
    assert len(first) == 1 and again == []


def test_a_non_starvation_death_or_an_earlier_cause_tick_writes_no_record():
    prior = _at_tick(_world(), SAMPLE_TICK)
    e = prior.entities[WHO]
    other = replace(prior, tick=SAMPLE_TICK + 3)
    object.__setattr__(other, "entities", {WHO: replace(e, lifecycle=replace(e.lifecycle, passive_death_cause=PassiveDeathCause.STARVATION,
                                                                              passive_death_cause_tick=SAMPLE_TICK))})  # stamped on an earlier tick
    assert _records(StarvationRecorder.observe(prior, other, _update())) == []


def _with_bush(state, *, charges, remembered):
    """``state`` with a berry bush beside the subject; ``remembered`` puts it in the subject's memory as last seen: open, with food."""
    e = state.entities[WHO]
    x, y = e.navigation.position
    bush = ResourceNodeState(id=901, kind="berry_bush", position=(x + 1.0, y), yields_item="wild_berries", remaining_charges=charges, max_charges=5, required_ticks=2)
    object.__setattr__(state, "resource_nodes", {901: bush})
    places = [KnownPlace("node:901", "berry_bush", bush.position, 0, PlaceSign(open=True, food_visible=True))] if remembered else []
    object.__setattr__(state, "entities", {WHO: with_known_places(replace(e, cognition=replace(e.cognition, memory=replace(e.cognition.memory, spatial=SpatialMemory()))), places, 8)})
    return state


def test_the_judged_set_is_within_the_true_set_while_memory_is_current():
    """Owner #1093 7763943155 (option A): column (b) is the true set again and column (a) is what the subject believed open. With current memory (a) holds nothing (b) lacks."""
    for carry, species in ((["travel_ration"], None), ([], None), (["travel_ration"], "wolf")):
        state = _world(carry=carry, species=species)
        assert set(_judged_ways(state.entities[WHO], state)) <= set(true_ways_in_reach(state.entities[WHO], state))


def test_food_the_subject_neither_knows_nor_perceives_is_true_but_not_judged():
    """Owner #1093 7763943155: the split the two columns exist to show."""
    state = _with_bush(_world(species="human"), charges=5, remembered=False)
    e = state.entities[WHO]
    assert WayKind.FORAGE in true_ways_in_reach(e, state) and WayKind.FORAGE not in _judged_ways(e, state)


def test_a_remembered_bush_since_emptied_is_judged_but_not_true():
    """Owner #1093 7763943155: (a) within (b) is not a general law. A stale memory holds a way that is no longer open; the subject believed it."""
    state = _with_bush(_world(species="human"), charges=0, remembered=True)
    e = state.entities[WHO]
    assert WayKind.FORAGE in _judged_ways(e, state) and WayKind.FORAGE not in true_ways_in_reach(e, state)


def test_the_record_is_deterministic_across_two_runs():
    payloads = []
    for _ in range(2):
        _reset()
        prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
        StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))
        (rec,) = _records(StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update()))
        payloads.append(rec.payload)
    assert payloads[0] == payloads[1]


def test_a_live_run_opens_with_the_header_and_closes_with_a_tally_that_matches_the_records():
    prior = _at_tick(_world(), SAMPLE_TICK)
    first = extract_events(prior, prior, SimpleNamespace(entity_updates={}))
    assert [e.event_type for e in first].count(CHANNEL_LIVE_EVENT) == 1
    died = extract_events(prior, _dying(prior, SAMPLE_TICK + 3), _update())
    assert [e.event_type for e in died].count(CHANNEL_LIVE_EVENT) == 0 and len(_records(died)) == 1
    tally = StarvationRecorder.tally_event(SAMPLE_TICK + 4)
    assert tally.event_type == CHANNEL_TALLY_EVENT
    assert tally.payload == {"starvation_deaths_seen": 1, "records_emitted": 1}


def test_an_off_mode_run_has_no_header_so_the_channel_reads_as_not_live():
    prior = _at_tick(_world(), SAMPLE_TICK)
    assert extract_events(prior, _dying(prior, SAMPLE_TICK + 3), _update(), ObservabilityMode.OFF) == []  # the kernel passes the mode
    assert StarvationRecorder._header_sent is False


def test_reset_run_state_clears_the_trail_the_counts_and_the_header():
    prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))
    StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update())
    _reset()
    assert not StarvationRecorder._union and not StarvationRecorder._attempted and not StarvationRecorder._recorded
    assert StarvationRecorder._deaths_seen == 0 and StarvationRecorder._header_sent is False


def _ate(prior, tick, drop=30.0):
    """The state after a meal: hunger lowered by ``drop``, nothing else changed."""
    ent = prior.entities[WHO]
    after = replace(prior, tick=tick)
    object.__setattr__(after, "entities", {WHO: replace(ent, biological=replace(ent.biological, hunger=ent.biological.hunger - drop))})
    return after


def _death_after(meal_tick):
    later = _at_tick(_world(carry=[]), meal_tick + 20)
    (rec,) = _records(StarvationRecorder.observe(later, _dying(later, meal_tick + 23), _update()))
    return rec.payload


def test_a_meal_with_no_intent_result_updates_the_last_meal_tick():
    """The free meal of an EAT with nothing carried is a direct update: hunger falls and no transfer result is produced."""
    prior = _at_tick(_world(), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={}))
    StarvationRecorder.observe(prior, _ate(prior, SAMPLE_TICK + 1), SimpleNamespace(entity_updates={WHO: SimpleNamespace(intent_results=[])}))
    payload = _death_after(SAMPLE_TICK + 1)
    assert payload["last_meal_tick"] == SAMPLE_TICK + 1
    assert payload["ways_open_in_reach_union"] == [] and payload["ways_attempted"] == []


def test_a_meal_below_the_escalated_line_updates_the_last_meal_tick():
    prior = _at_tick(_world(hunger=ESCALATION_ONSET * HUNGER_LINE - 10.0), SAMPLE_TICK)
    StarvationRecorder.observe(prior, _ate(prior, SAMPLE_TICK + 1, drop=5.0), _update(_result("CARRIED_FOOD", accepted=True)))
    assert _death_after(SAMPLE_TICK + 1)["last_meal_tick"] == SAMPLE_TICK + 1


def test_an_attempt_below_the_escalated_line_still_does_not_count():
    prior = _at_tick(_world(carry=["travel_ration"], hunger=ESCALATION_ONSET * HUNGER_LINE - 10.0), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, _update(_result("CARRIED_FOOD", accepted=False)))  # tried, rejected, not hungry enough to count
    later = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK + 10)
    assert _death_after(SAMPLE_TICK + 10)["ways_attempted"] == [] and later.tick == SAMPLE_TICK + 10


def test_a_corpse_meal_is_a_scavenge_attempt_and_a_meal():
    prior = _at_tick(_world(), SAMPLE_TICK)
    StarvationRecorder.observe(prior, prior, _update(_result("CORPSE_FOOD", accepted=False, source_id=7)))  # tried, nothing eaten
    (rec,) = _records(StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update()))
    assert rec.payload["ways_attempted"] == ["SCAVENGE"]
    StarvationRecorder.reset_run_state()
    _reset()
    StarvationRecorder.observe(prior, _ate(prior, SAMPLE_TICK + 1), _update(_result("CORPSE_FOOD", accepted=True, source_id=7)))
    payload = _death_after(SAMPLE_TICK + 1)
    assert payload["last_meal_tick"] == SAMPLE_TICK + 1 and payload["ways_attempted"] == []


def test_a_real_kernel_run_writes_the_header_one_record_and_a_matching_tally(monkeypatch):
    """End to end through the kernel's observability phase: a lone starving person dies, the record and the live header are in its events."""
    from src.config.profiles import PROD_SMALL
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED

    monkeypatch.setattr("src.engine.apply.need_rates", lambda entity: (0.5, 0.0))
    monkeypatch.setattr("src.engine.starvation.hp_loss_period", lambda max_hp: 20)  # the staged body loses its one HP within a few ticks of the line
    state = _world(hunger=94.0)
    e = state.entities[WHO]
    object.__setattr__(state, "entities", {WHO: replace(e, combat=replace(e.combat, hp=1, max_hp=1, atk=1))})
    ObservabilityConfig.set_override_mode(ObservabilityMode.LIGHT)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                    flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor())
    seen = []
    kernel._event_listeners.append(lambda events: seen.extend(events))
    try:
        for _ in range(4000):
            kernel.tick_once()
            if not kernel._state.entities[WHO].combat.alive:
                break
        tally = StarvationRecorder.tally_event(kernel._state.tick)
    finally:
        kernel.shutdown()
        ObservabilityConfig.set_override_mode(None)
    assert not kernel._state.entities[WHO].combat.alive, "the staged subject never starved"
    assert [e.event_type for e in seen].count(CHANNEL_LIVE_EVENT) == 1
    assert len(_records(seen)) == 1 and tally.payload["starvation_deaths_seen"] == 1
    assert all(e.severity == "WARNING" for e in seen if e.source_system == "starvation_record"), "INFO would be dropped or sampled under pressure"
    assert kernel._event_recorder.event_count_by_type.get(CHANNEL_TALLY_EVENT) == 1, "shutdown must close the channel with its tally"


def test_a_meat_eater_with_prey_and_a_carcass_in_reach_lists_hunt_and_scavenge_and_no_plant_or_inn_way():
    """Diet decides the ways (D42/D44): the hunting batch's real kinds stand in (wolf: meat-only; goblin: believed low danger)."""
    from src.core.state import AuthoritativeState, CorpseState, ItemStack
    from tests.helpers.clock import DAY_WORLD_TIME
    from tests.unit.ai.test_hunt_steps import _carcass, _goblin, _wolf, _consumers  # noqa: F401 (the module-scoped consumer fixture)

    from tests.unit.ai.test_hunt_steps import _dead_goblin, _sighted

    wolf, goblin, carcass = _wolf(), _goblin(), _carcass()
    # the fixture hunter is an unprofiled 'monster' body until step 5 gives it a real species (see the step-5 fixture ask); DAY keeps it perceiving (owner #715 6967527078)
    # 2026-12-07, owner yes #1045 7487662155 (S2a fixture batch 3): the scene adds the dead goblin the corpse names (alive False, at the corpse's tile) and the wolf has sighted the carcass 5 tiles away, built by the real carcass_kind / carcass_sign.
    state = AuthoritativeState(world_time=DAY_WORLD_TIME, tick=5, seed=1, entities={wolf.id: wolf, goblin.id: goblin, 3: _dead_goblin(3, carcass.position)}, corpses={carcass.id: carcass})
    wolf = _sighted(wolf, state)
    ways = ways_in_reach(wolf, state)
    assert WayKind.HUNT_EAT_RAW in ways and WayKind.SCAVENGE in ways
    assert WayKind.INN_MEAL not in ways and WayKind.FORAGE not in ways


def test_a_profile_with_no_observability_budget_writes_nothing_so_the_channel_reads_as_not_live():
    """The scale profile (zero observability budget) must accumulate no telemetry, not even the header; the channel then reads as not live (no-data)."""
    StarvationRecorder.configure(10, ESCALATION_ONSET * HUNGER_LINE, should_run, live=False)
    prior = _at_tick(_world(carry=["travel_ration"]), SAMPLE_TICK)
    assert StarvationRecorder.observe(prior, prior, SimpleNamespace(entity_updates={})) == []
    assert StarvationRecorder.observe(prior, _dying(prior, SAMPLE_TICK + 3), _update()) == []
    assert StarvationRecorder.closing_event({}) is None
