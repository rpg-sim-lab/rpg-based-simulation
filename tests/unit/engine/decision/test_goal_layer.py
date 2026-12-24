"""The goal layer reads the scored brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, step 2.5): one flight bid, engagements
that are worth holding, the shift's threat test, the pass a sighting earns, and a cornered body that leaves an idle stranger alone.
The threat lists and the way out are pinned, so no case turns on a faction table or on the gate world's regions."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.present_threat import sights_a_fight, still_worth_engaging
from src.ai.goals.scorers import CombatRetreatScorer
from src.core.dirty import DirtySet
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.updates import StateUpdate
from src.engine.decision import danger_reading
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide, flee_bid
from src.engine.work_wake import held_work_is_threatened
from src.systems.strategic_systems.work_queue import StrategicWorkQueue
from tests.unit.engine.decision.helpers import DAY, FOE, ME, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)

DUE_TICK = 100 * (DAY // 100) + 10 - ME  # an ordinary turn of ME that no sweep step of 100 lands on


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _listed(monkeypatch, *ids):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset(ids))


def _me(templates):
    """An average body: band 1, half brave, full stamina, that has met the other."""
    me = fighter(templates, ME, 10, known=(FOE,))
    return replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.5)),
                   stamina=replace(me.stamina, current=me.stamina.max_stamina))


def test_a_cornered_body_does_not_walk_up_to_an_idle_stronger_stranger(world, templates, monkeypatch):
    _listed(monkeypatch, FOE)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: None)
    me = _me(templates)
    state = scene(world, me, struck(fighter(templates, FOE, 13, band=3), ME))
    reading = read_danger(me, state)
    decision = decide(me, state, reading)
    assert reading.total > 0
    assert [s.proposal.bid for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE] == [0.0]
    assert decision.choice.winner is None


def test_a_held_flights_bid_is_the_same_in_the_goal_layer_and_in_the_brain(world, templates):
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (FOE,)), DAY - 1)
    me = struck(_me(templates), FOE)
    me = replace(me, task=replace(me.task, held_intent=held))
    state = scene(world, me, fighter(templates, FOE, 11))
    reading = read_danger(me, state)
    winner = decide(me, state, reading).choice.winner
    assert winner.proposal.action is HeldAction.FLEE and winner.head_start > 0
    assert flee_bid(me, state, reading) == winner.total
    assert CombatRetreatScorer().score(me, state).utility == winner.total


@pytest.mark.parametrize("taken, worth", [(0, True), (1, False)])
def test_a_body_that_has_landed_a_blow_on_me_is_not_engaged(world, templates, monkeypatch, taken, worth):
    _listed(monkeypatch)
    me = _me(templates)
    record = FightRecord((FightOpponent(FOE, 1, None, taken=taken),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    me = replace(me, combat=replace(me.combat, fight_record=record))
    foe = struck(fighter(templates, FOE, 11, band=0), ME)
    assert still_worth_engaging(me, foe, scene(world, me, foe)) is worth


@pytest.mark.parametrize("struck_me, threatened", [(False, False), (True, True)])
def test_only_an_engaged_or_closing_threat_ends_a_shift(world, templates, monkeypatch, struck_me, threatened):
    _listed(monkeypatch, FOE)
    me = struck(_me(templates), FOE) if struck_me else _me(templates)
    assert held_work_is_threatened(me, scene(world, me, fighter(templates, FOE, 11))) is threatened


@pytest.mark.parametrize("tick, sighted", [(DUE_TICK, True), (DUE_TICK + 1, False)])
def test_a_body_in_sight_it_may_fight_earns_a_pass_on_the_ordinary_turn(world, templates, tick, sighted):
    me = _me(templates)
    state = replace(scene(world, me, struck(fighter(templates, FOE, 13, band=0), ME)), tick=tick)
    assert sights_a_fight(me, state) is sighted
    queue = StrategicWorkQueue.build(state, StateUpdate(), DirtySet(), budget=10, sweep_interval=100, due_cadence=20)
    assert (ME in queue) is sighted


def test_nobody_in_sight_earns_no_pass(world, templates):
    me = _me(templates)
    assert sights_a_fight(me, replace(scene(world, me), tick=DUE_TICK)) is False
