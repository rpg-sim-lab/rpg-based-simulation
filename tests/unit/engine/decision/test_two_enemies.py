"""A strike answers only the danger of the kind of threat it is aimed at (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). The
defence strike is aimed at one body; a chosen target that is another body bids its motive alone. The threat lists are pinned, so a body is a threat
only where a row says so, and a body that struck nobody is made a lawful target by the decider's own blow on it."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.engine.decision import danger_reading
from src.engine.decision import decide as decide_module
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from tests.unit.engine.decision.helpers import DAY, FOE, ME, OTHER, fighter, scene, struck
from tests.unit.engine.test_power_judgement import RULES, templates, world  # noqa: F401 (fixtures)

A, B = OTHER, FOE  # A is the other body, B the one that attacks or closes


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    for module in ("decision.danger_reading", "decision.decide", "power_judgement"):
        monkeypatch.setattr(f"src.engine.{module}.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _listed(monkeypatch, *ids):
    monkeypatch.setattr(danger_reading, "_listed_ids", lambda *a: frozenset(ids))


def _cornered(monkeypatch):
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: None)


def _me(templates):
    """An average body: band 1, half brave, full stamina. It has met both others, so it judges each by its real band."""
    me = fighter(templates, ME, 10, known=(A, B))
    return replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.5)),
                   stamina=replace(me.stamina, current=me.stamina.max_stamina))


def _choosing(me, quarry, kind=GoalKind.COMBAT_ENGAGE, objective_kind=ObjectiveKind.DEFEAT_ENEMY):
    objective = ObjectiveState(id="step", kind=objective_kind, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    return replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _hunting(me, quarry):
    return _choosing(me, quarry, GoalKind.HUNGER, ObjectiveKind.REACH_LOCATION)


def _closing(body):
    """``body`` after a step this tick from one tile further east."""
    x, y = body.navigation.position
    return replace(body, navigation=replace(body.navigation, last_position=(x + 1.0, y), last_moved_tick=DAY))


def _decide(world, me, *others):
    state = scene(world, me, *others)
    return decide(me, state, read_danger(me, state))


def _strikes(decision):
    return {s.proposal.subject.ids[0]: s.proposal for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE}


def _open_ground_scene(templates):
    me = _choosing(struck(_me(templates), B), A)
    return me, struck(fighter(templates, A, 9), ME), fighter(templates, B, 11)


def test_the_chosen_target_is_never_struck_while_another_body_is_engaged(world, templates, monkeypatch):
    _listed(monkeypatch, A, B)
    decision = _decide(world, *_open_ground_scene(templates))
    assert decision.choice.winner.proposal.action is HeldAction.FLEE
    assert decision.target is None


def test_cornered_the_body_strikes_its_attacker_and_the_chosen_bid_is_motive_only(world, templates, monkeypatch):
    _listed(monkeypatch, A, B)
    _cornered(monkeypatch)
    decision = _decide(world, *_open_ground_scene(templates))
    terms = dict(_strikes(decision)[A].terms)
    assert _strikes(decision)[A].bid == pytest.approx(terms["motive"]) and terms["motive"] > 0 and terms["grudge"] == 0.0
    assert decision.choice.winner.proposal.subject.ids == (B,)
    assert decision.target.id == B


def test_a_chosen_target_engaged_and_in_reach_is_the_defence_target(world, templates, monkeypatch):
    """B is weaker, so it has the larger strike weight; the chosen target comes first."""
    _listed(monkeypatch, A, B)
    me = _choosing(struck(_me(templates), A, B), A)
    decision = _decide(world, me, fighter(templates, A, 9), fighter(templates, B, 11, band=0))
    assert set(_strikes(decision)) == {A}


def test_easy_prey_lends_no_chance_to_win_to_the_danger_of_a_stronger_closing_body(world, templates, monkeypatch):
    _listed(monkeypatch, B)
    me = _hunting(_me(templates), A)
    wolf = struck(_closing(fighter(templates, B, 13, band=2)), ME)
    decision = _decide(world, me, struck(fighter(templates, A, 9, band=0), ME), wolf)
    strikes = _strikes(decision)
    prey, against = dict(strikes[A].terms), dict(strikes[B].terms)
    assert strikes[A].bid == pytest.approx(prey["motive"])
    assert (decision.answers.win_chance, decision.answers.strike_weight) == (against["win"], against["weight"])
    assert against["win"] < prey["win"]


def test_an_adjacent_attacker_is_struck_before_an_engaged_archer_at_range(world, templates, monkeypatch):
    """The archer is weaker, so it has the larger strike weight; reach comes first."""
    _listed(monkeypatch, A, B)
    archer = fighter(templates, A, 15, band=0)
    archer = replace(archer, combat=replace(archer.combat, range=6))
    decision = _decide(world, struck(_me(templates), A, B), archer, fighter(templates, B, 11))
    assert set(_strikes(decision)) == {B}


def test_a_weaker_body_closing_on_a_hunter_does_not_end_the_hunt(world, templates, monkeypatch):
    _listed(monkeypatch, B)
    me = _hunting(_me(templates), A)
    closer = struck(_closing(fighter(templates, B, 13, band=0)), ME)
    decision = _decide(world, me, struck(fighter(templates, A, 9, band=0), ME), closer)
    assert decision.choice.winner.proposal.action is HeldAction.STRIKE
    assert decision.target.id == A


def test_a_chosen_target_in_view_with_no_threat_bids_its_motive(world, templates, monkeypatch):
    _listed(monkeypatch)
    me = _hunting(_me(templates), A)
    decision = _decide(world, me, struck(fighter(templates, A, 11, band=0), ME))
    strike = _strikes(decision)[A]
    assert decision.reading.total == 0.0 and strike.bid == pytest.approx(dict(strike.terms)["motive"]) and strike.bid > 0


def test_with_no_defence_strike_counted_hits_do_not_lower_the_chance_to_get_away(world, templates, monkeypatch):
    """The closing body may not be struck (no permission), so the easy near one, which may, does not answer for it."""
    _listed(monkeypatch, A, B)
    record = FightRecord((FightOpponent(B, 1, None, hits_since_fleeing=2),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    me = _me(templates)
    me = replace(me, combat=replace(me.combat, fight_record=record))
    decision = _decide(world, me, struck(fighter(templates, A, 9, band=0), ME), _closing(fighter(templates, B, 13, band=2)))
    assert _strikes(decision) == {} and decision.answers.strike is None
    assert decision.answers.chance_to_get_away == 1.0
