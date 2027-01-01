"""What wakes a body with a running action, and the head start of going on (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING)."""
from dataclasses import replace
from functools import partial

import pytest

import src.core.registries  # noqa: F401
from src.content.decision_settings import decision_settings
from src.content.interruption_schema import (
    BUSY_WAKE_WORDS,
    InterruptionSettingsDefinition,
    InterruptionSettingsError,
)
from src.content.interruption_settings import interruption_settings
from src.content.repository import _schema_error_text
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.busy import ENDED_ACTION_KEY
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.decision_bids import Proposal, choose
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, ResourceNodeState, TaskComponent
from src.core.updates import StateUpdate
from src.engine import action_wake, interruption
from src.engine.cadence import SystemCadence
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.policy import GovernorPolicy
from src.engine.scheduler import ADJACENCY_WAKE_COOLDOWN, DeterministicScheduler

action_woken = partial(action_wake.action_woken, threat_every=ADJACENCY_WAKE_COOLDOWN)

TICK = 501
PRESSING = ESCALATION_ONSET * HUNGER_LINE
RECORD = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, 101), since_tick=400, until_tick=600)


def _body(*, record=RECORD, hunger=10.0, payload=None, sleep_debt=0.0, hit_tick=None, alive=True):
    one = (V2EntityBuilder(1).kind("human").location(0.0, 0.0).combat(hp=100, max_hp=100, readiness=100.0, alive=alive)
           .lifecycle(active=True).biological(hunger=hunger, sleep_debt=sleep_debt).build())
    if hit_tick is not None:
        one = replace(one, combat=replace(one.combat, last_hit_tick=hit_tick))
    return replace(one, action=record, task=TaskComponent(work_kind="ENTITY_ACT", payload=payload or {}))


def _state(body, tick=TICK):
    return AuthoritativeState(tick=tick, seed=1, entities={body.id: body})


def _switched_off(monkeypatch, word):
    settings = interruption_settings()
    off = settings.model_copy(update={"busy_wakes": {**settings.busy_wakes, word: False}})
    monkeypatch.setattr(action_wake, "interruption_settings", lambda: off)
    monkeypatch.setattr(interruption, "interruption_settings", lambda: off)


def _reported(body):
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=9, place=(1.0, 0.0), first_tick=TICK - 1, last_tick=TICK - 1, sense=DangerSense.HEARD, source_id=None)
    memory = replace(body.cognition.memory, dangers=(report,))
    return replace(body, cognition=replace(body.cognition, memory=memory))


def _staged(word, monkeypatch):
    """A body and state in which ``word`` is the only event."""
    if word == "hit":
        return _body(hit_tick=TICK - 1)
    if word == "threat":
        monkeypatch.setattr(action_wake, "held_work_is_threatened", lambda e, s: True)
        return _body()
    if word == "cry":
        return _reported(_body())
    if word == "need":
        return _body(hunger=PRESSING + 0.001)
    if word == "swing_seen":   # who it wakes: tests/unit/combat/test_swing_seen.py
        monkeypatch.setattr(action_wake, "swing_seen_wakes", lambda e, s, strikers: True)
        return _body()
    return _body(record=None, payload={ENDED_ACTION_KEY: word})


@pytest.mark.parametrize("word", BUSY_WAKE_WORDS)
def test_each_event_wakes_and_switched_off_in_data_it_no_longer_does(word, monkeypatch):
    body = _staged(word, monkeypatch)
    tick = TICK + 1 if (TICK + body.id) % 2 else TICK
    state = _state(body, TICK if word != "threat" else tick)
    assert action_woken(body, state)
    _switched_off(monkeypatch, word)
    assert not action_woken(body, state)


def test_with_no_event_a_busy_body_is_not_woken_and_does_not_think_at_its_usual_turns():
    body = _body()
    policy = GovernorPolicy(system_cadence=SystemCadence(strategic_intelligence=10))
    for tick in range(TICK, TICK + 30):
        items, _ = DeterministicScheduler().select_work(_state(body, tick), policy)
        assert items == [], tick


def test_a_threat_that_stays_wakes_every_second_tick(monkeypatch):
    monkeypatch.setattr(action_wake, "held_work_is_threatened", lambda e, s: True)
    body = _body()
    ticks = [t for t in range(TICK, TICK + 20) if action_woken(body, _state(body, t))]
    assert len(ticks) == 10 and all(b - a == 2 for a, b in zip(ticks, ticks[1:]))


@pytest.mark.parametrize("body", [_body(alive=False, hit_tick=TICK - 1), _body(sleep_debt=10_000.0, hit_tick=TICK - 1)], ids=["dead", "collapsed"])
def test_a_dead_or_collapsed_body_is_woken_by_nothing(body):
    assert not action_woken(body, _state(body))


def test_a_need_wakes_on_the_tick_it_comes_to_press_and_the_next_only():
    rate = interruption.need_rates(_body())[0]
    woken = [step for step in range(-3, 6) if action_woken(body := _body(hunger=PRESSING + 0.5 * rate + step * rate), _state(body))]
    assert woken == [0, 1]


def test_a_need_that_pressed_when_the_action_began_does_not_wake():
    for since in (TICK, TICK - 1):
        rate = interruption.need_rates(_body())[0]
        body = _body(record=replace(RECORD, since_tick=since), hunger=PRESSING + 2.5 * rate)
        assert not action_woken(body, _state(body)), since


def test_hunger_does_not_wake_an_action_that_serves_hunger(monkeypatch):
    row = interruption.action_row(RECORD.action)
    body = _body(hunger=PRESSING + 0.001)
    assert action_woken(body, _state(body))
    monkeypatch.setattr(interruption, "action_row", lambda action_id: row.model_copy(update={"serves_need": "hunger"}))
    assert not action_woken(body, _state(body))


def test_a_gatherer_whose_item_is_finished_thinks_in_the_next_tick():
    node = ResourceNodeState(id=101, kind="wood_node", position=(0.0, 1.0), yields_item="wood", remaining_charges=3, max_charges=3, required_ticks=10)
    body = _body(record=replace(RECORD, until_tick=TICK))
    state = replace(_state(body), resource_nodes={101: node})
    turn = BodyActionPhase.run(state, StateUpdate()).entity_updates[body.id]
    assert turn.task.payload_set == {ENDED_ACTION_KEY: "action_ended"}
    after = _body(record=None, payload=turn.task.payload_set)
    policy = GovernorPolicy(system_cadence=SystemCadence(strategic_intelligence=10))
    for tick in range(TICK + 1, TICK + 11):  # whatever its usual turn
        items, _ = DeterministicScheduler().select_work(_state(after, tick), policy)
        assert [i.work_kind for i in items] == ["ENTITY_BRAIN"], tick


def test_going_on_gets_its_head_start_and_only_something_clearly_better_stops_it():
    rules = decision_settings()
    carry = Proposal(None, None, 40.0)
    for bid, winner in ((40.0 + 10.0, None), (40.0 + 20.0, HeldAction.EAT_HERE)):
        choice = choose((Proposal(HeldAction.EAT_HERE, None, bid), carry), None, rules, going_on=15.0)
        assert choice.winner.proposal.action is winner
        assert [s.head_start for s in choice.scored] == [0.0, 15.0]


@pytest.mark.parametrize("change", ["unknown", "missing"])
def test_an_unknown_or_missing_word_stops_the_load_naming_the_file(change):
    settings = interruption_settings()
    words = dict(settings.busy_wakes)
    if change == "unknown":
        words["noise"] = True
    else:
        del words["cry"]
    item = {**settings.model_dump(), "busy_wakes": words}
    with pytest.raises(ValueError) as caught:
        InterruptionSettingsDefinition(**item)
    with pytest.raises(InterruptionSettingsError, match="interruption_settings.yaml"):
        _schema_error_text("strategy.interruption_settings", item, caught.value)
