"""TCK-20261115-PAST-THE-STARVING-LINE-THE-TACTICAL-STEP-TURNS-AWAY-FROM-A-MEAL-WITHOUT-WEIGHING-HUNGER (traced shape A: crowded s45 e5, t2155).

A hit keeps its hitter engaged only while the hitter can still reach the subject, on both sides of the starving line. A slower hitter that can reach is fled, one as fast is struck by a body this badly hurt; one left behind is
a near threat (the subject's own wound), answered by the comparison of the bids. Real frontier_living_world seed-42 merchant 37 (wounded, gold 0) with raider 24 and a
hunger project on inn 20003, as in test_held_panic_falls_through.py.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.decision_bids import ThreatStanding
from src.core.held_intent import HeldAction
from src.core.movement_modes import MovementMode
from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.candidate_selector import CARRY_ON_DECIDED
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import carry_on_proposal, comparison_row, decide
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.scenario import compile_world

MERCHANT = 37
HUNTER = 24  # raider 24: a faction-hostile non-predator, the traced shape (crowded raiders); a predator_hunter would be avoided by its own branch (FLEE_THREAT) instead
INN = (40.0, 31.0)
HUNGER_SCORE_AT_100 = 160.0  # what the real goal pass scores a hunger project at hunger 100


def _scene(hunter_at, hunger=100.0, ago=3, score=0.0, hunter_kind=None):
    state = compile_world("frontier_living_world", 42)
    m, h = state.entities[MERCHANT], state.entities[HUNTER]
    h = replace(h, kind=hunter_kind or h.kind)
    m = replace(m, navigation=replace(m.navigation, position=(30.0, 30.0), movement_mode=MovementMode.REGROUP, target=INN),
                combat=replace(m.combat, hp=10, max_hp=85, last_attacker_id=HUNTER, last_hit_attackers=(HUNTER,), last_hit_tick=state.tick - ago),
                biological=replace(m.biological, hunger=hunger), inventory=replace(m.inventory, gold=0))
    h = replace(h, navigation=replace(h.navigation, position=hunter_at))
    obj = ObjectiveState(id="hunger_20003", kind=ObjectiveKind.REACH_LOCATION, target="20003", status=ObjectiveStatus.ACTIVE)
    proj = ProjectState(id="proj_hunger_1", kind="hunger", status=ProjectStatus.ACTIVE, objectives=[obj], active_objective_id=obj.id, score=score)
    m = replace(m, strategic=replace(m.strategic, projects={proj.id: proj}, current_project_id=proj.id, current_objective_id=obj.id))
    object.__setattr__(state, "entities", {MERCHANT: m, HUNTER: h})
    return state, m


def _reason(update):
    return (update.task.payload_set or {}).get("reason") if update.task else None


def test_a_starving_wounded_subject_hit_by_a_hitter_out_of_reach_is_not_put_to_flight_and_takes_the_need_path():
    state, merchant = _scene((30.0, 25.0), score=HUNGER_SCORE_AT_100)  # five tiles behind, resting
    update = TacticalDecisionSystem.evaluate_entity_intent(state, merchant)
    assert _reason(update) == CARRY_ON_DECIDED  # carrying on outbids keeping away: no flight reason of any kind
    assert update.navigation is not None and tuple(update.navigation.target_set) == INN  # the need path: the step toward the inn the hunger project points at


def _assert_the_hitter_is_fled(state, merchant):
    update = TacticalDecisionSystem.evaluate_entity_intent(state, merchant)
    assert update.task is not None and update.task.work_kind_set == "ENTITY_MOVE"
    payload = update.task.payload_set or {}
    assert payload.get("reason") == "FLEE_THREAT" and payload.get("action") != "EAT", payload
    held = update.task.held_intent_set
    assert held is not None and held.action is HeldAction.FLEE and HUNTER in held.subject.ids
    assert tuple(payload["target_position"]) != INN
    assert update.navigation is None or update.navigation.target_set != INN


def test_the_control_with_the_hitter_counted_in_reach_flees_it(monkeypatch):
    import src.engine.decision.danger_reading as danger_reading

    in_reach = danger_reading._in_reach

    def hunter_in_reach(entity, other, rules):  # the old hit keeps the hunter engaged where the reach test would let it go
        return other.id == HUNTER or in_reach(entity, other, rules)

    monkeypatch.setattr(danger_reading, "_in_reach", hunter_in_reach)
    _assert_the_hitter_is_fled(*_scene((30.0, 25.0)))


def test_the_same_subject_with_the_hitter_adjacent_flees_it():
    _assert_the_hitter_is_fled(*_scene((30.0, 29.0), hunter_kind="troll"))  # slower than the merchant: no blow expected on the way


def test_the_same_subject_with_an_adjacent_hitter_that_is_not_slower_strikes_it():
    """10 health of 85 and blows on the way: flight looks worse than the strike."""
    state, merchant = _scene((30.0, 29.0))
    payload = TacticalDecisionSystem.evaluate_entity_intent(state, merchant).task.payload_set or {}
    assert payload.get("action") == "ATTACK" and payload.get("target_id") == HUNTER, payload


def test_below_the_starving_line_a_hitter_out_of_reach_is_a_near_threat_and_keeping_away_outbids_carrying_on():
    state, merchant = _scene((30.0, 25.0), hunger=80.0)
    reading = read_danger(merchant, state)
    assert [(t.body.id, t.standing) for t in reading.threats] == [(HUNTER, ThreatStanding.NEAR)]
    row = comparison_row(MERCHANT, state.tick, decide(merchant, state, reading, (carry_on_proposal(merchant, reading),)))
    bids = {p["action"]: p["bid"] for p in row["proposals"]}
    assert bids == {"KEEP_AWAY": pytest.approx(50.0), "CARRY_ON": pytest.approx(0.0)}, bids
    assert row["winner"] == "KEEP_AWAY"
    update = TacticalDecisionSystem.evaluate_entity_intent(state, merchant)
    assert update.task.work_kind_set == "ENTITY_MOVE" and _reason(update) == "KEEP_DISTANCE"
