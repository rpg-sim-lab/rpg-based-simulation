"""The whole-state body pass: one ``body_died`` per death, hunger crossings for bodies with no update, one cause function shared with the run ledger, small-K milestones
(TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER, rpg-planner's review of #1102)."""
from __future__ import annotations

import itertools
import random
from types import SimpleNamespace

import pytest

from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import PassiveDeathCause
from src.core.need_lines import STARVING_LINE, WEAKENED_LINE
from src.observability import starvation_watch
from src.observability.extraction import bodies
from src.observability.extraction.bodies import body_events, died_event
from src.observability.extraction.hunger import hunger_events
from src.observability.lifecycle_payloads import death_cause_name
from src.observability.run_ledger import RunLedger
from src.observability.starvation_watch import WatchSettings


def _life(passive=None, reason=None, record=None):
    return SimpleNamespace(passive_death_cause=passive, death_reason=reason, death_record=record)


def _body(hunger=50.0, alive=True, life=None, kind="orc"):
    return SimpleNamespace(kind=kind, combat=SimpleNamespace(alive=alive, hp=10), biological=SimpleNamespace(hunger=hunger), lifecycle=life or _life(),
                           cognition=SimpleNamespace(memory=SimpleNamespace(spatial=SimpleNamespace(swept_cells={}))))


def _ctx(prior, current, tick=7):
    return SimpleNamespace(tick=tick, update=SimpleNamespace(entity_updates={}), prior_state=SimpleNamespace(entities=prior, tick=tick - 1), current_state=SimpleNamespace(entities=current, tick=tick))


@pytest.fixture(autouse=True)
def _watch_and_group(monkeypatch):
    monkeypatch.setattr(bodies, "kind_group", lambda e: "orcs")
    monkeypatch.setattr("src.observability.extraction.hunger.kind_group", lambda e: "orcs")
    starvation_watch.set_current_watch(WatchSettings(stuck_ticks=8, meal_min_drop=1.0))
    yield
    starvation_watch.set_current_watch(None)


def _types(events):
    return [e.event_type for e in events]


# ---- body_died
def test_a_death_in_place_emits_one_body_died_with_the_typed_cause():
    record = DeathRecord(cause=DeathCause.COMBAT, tick=7, last_attacker_id=3, hazard_kind=None)
    prior, current = {1: _body(), 2: _body()}, {1: _body(alive=False, life=_life(reason="COMBAT", record=record)), 2: _body()}
    events = body_events(_ctx(prior, current))
    assert _types(events) == ["body_died"] and events[0].entity_id == 1
    assert events[0].payload == {"kind": "orc", "kind_group": "orcs", "cause": "COMBAT", "last_attacker_id": 3, "hazard_kind": None}


def test_a_body_that_was_already_dead_or_appears_dead_emits_nothing():
    dead = _body(alive=False, life=_life(reason="COMBAT"))
    assert body_events(_ctx({1: dead}, {1: dead})) == []
    assert body_events(_ctx({}, {1: dead})) == []
    assert died_event(_ctx({}, {}), 1, dead, SimpleNamespace()) == []  # a stand-in with no combat


def test_a_state_that_is_not_an_id_to_body_mapping_yields_nothing():
    assert body_events(SimpleNamespace(tick=1, prior_state=SimpleNamespace(entities=object()), current_state=SimpleNamespace(entities=object()))) == []


# ---- hunger crossings for every body, update or not
def test_a_body_with_no_entity_update_still_gets_its_hunger_events():
    prior, current = {1: _body(hunger=90.0), 2: _body(hunger=10.0)}, {1: _body(hunger=96.0), 2: _body(hunger=11.0)}
    events = body_events(_ctx(prior, current))  # the context's update has no entity_updates at all
    assert _types(events) == ["hunger_starving_entered"] and events[0].entity_id == 1


def test_a_body_that_appears_at_or_above_a_line_enters_it():
    events = body_events(_ctx({}, {5: _body(hunger=99.0), 6: _body(hunger=90.0), 7: _body(hunger=20.0)}))
    assert [(e.event_type, e.entity_id) for e in events] == [("hunger_weakened_entered", 5), ("hunger_starving_entered", 5), ("hunger_weakened_entered", 6)]


def test_a_stand_in_without_a_combat_component_emits_no_hunger_events():
    stand_in = SimpleNamespace(biological=SimpleNamespace(hunger=99.0))
    assert hunger_events(_ctx({}, {}), 1, stand_in, _body(hunger=10.0)) == []


def test_starving_entered_counts_equal_the_upward_crossings_of_the_line_in_a_hunger_series():
    rng = random.Random(1211)
    for _ in range(40):
        series = [rng.uniform(60.0, 100.0) if rng.random() < 0.6 else rng.uniform(0.0, 100.0) for _ in range(60)]
        expected_starving = sum(1 for a, b in itertools.pairwise(series) if a < STARVING_LINE <= b)
        expected_weakened = sum(1 for a, b in itertools.pairwise(series) if a < WEAKENED_LINE <= b)
        seen = {"hunger_starving_entered": 0, "hunger_weakened_entered": 0}
        for n, (a, b) in enumerate(itertools.pairwise(series), start=1):
            for e in body_events(_ctx({1: _body(hunger=a)}, {1: _body(hunger=b)}, tick=n)):
                if e.event_type in seen:
                    seen[e.event_type] += 1
        assert seen == {"hunger_starving_entered": expected_starving, "hunger_weakened_entered": expected_weakened}


# ---- one cause function
_PASSIVE = (None, PassiveDeathCause.STARVATION, PassiveDeathCause.SLEEP_DEPRIVATION)
_REASONS = (None, *[c.value for c in DeathCause], "garbage")
_RECORDS = (None, *[DeathRecord(cause=c, tick=1) for c in DeathCause])


def _reference(passive, reason, record):
    if passive is not None:
        return passive.value
    if reason:
        return reason
    if record is not None and record.cause is not DeathCause.UNKNOWN:
        return record.cause.value
    return "unknown"


def test_the_cause_function_has_one_precedence_over_every_pairing():
    for passive, reason, record in itertools.product(_PASSIVE, _REASONS, _RECORDS):
        assert death_cause_name(_life(passive, reason, record)) == _reference(passive, reason, record), (passive, reason, record)


def test_an_unknown_record_never_outranks_a_real_passive_cause():
    unknown = DeathRecord(cause=DeathCause.UNKNOWN, tick=1)
    assert death_cause_name(_life(PassiveDeathCause.STARVATION, None, unknown)) == "STARVATION"
    assert death_cause_name(_life(None, None, unknown)) == "unknown"


def test_the_run_ledger_tallies_the_same_cause_the_event_carries_for_every_pairing():
    for passive, reason, record in itertools.product(_PASSIVE, _REASONS, _RECORDS):
        RunLedger.reset_run_state()
        life = _life(passive, reason, record)
        prior = SimpleNamespace(entities={1: _body()})
        current = SimpleNamespace(entities={1: _body(alive=False, life=life)})
        RunLedger._count_deaths(prior, current)
        event_cause = body_events(_ctx(prior.entities, current.entities))[0].payload["cause"]
        assert [key.split("|")[-1] for key in RunLedger._deaths] == [event_cause], (passive, reason, record)
    RunLedger.reset_run_state()


# ---- milestones for small K
def _milestones(k, ticks=20):
    RunLedger.reset_run_state()
    RunLedger.configure(True, WatchSettings(stuck_ticks=k, meal_min_drop=1.0))
    prior = SimpleNamespace(tick=0, entities={1: _body(hunger=100.0)})
    seen = []
    for n in range(1, ticks + 1):
        current = SimpleNamespace(tick=n, entities={1: _body(hunger=100.0)})
        seen.extend(e.payload["ticks_at_starving_line"] for e in RunLedger._count_starving(prior, current, SimpleNamespace(entity_updates={})))
        prior = current
    RunLedger.reset_run_state()
    return seen


def test_the_quarter_milestone_is_below_k_and_k_below_four_is_refused_by_the_settings():
    assert _milestones(4, 9) == [1, 4, 8]  # a quarter (ceil), then each whole multiple of K
    assert _milestones(5, 11) == [2, 5, 10]
    assert _milestones(8, 20) == [2, 8, 16]
    from src.observability.starvation_watch import parse_watch_settings
    for small in (1, 2, 3):
        with pytest.raises(ValueError, match="stuck_ticks"):
            parse_watch_settings({"stuck_ticks": small, "meal_min_drop": 1.0}, "starvation_watch.yaml")
