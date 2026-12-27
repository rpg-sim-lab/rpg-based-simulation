"""The scored brain's one decision, its carry-on bid and the held intent it writes (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).
The way out is pinned, so no case turns on the gate world's regions."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus
from src.core.updates import EntityUpdate
from src.engine import appraisal, power_judgement
from src.engine.decision import decide as decide_module
from src.engine.decision import danger_reading
from src.engine.decision.decide import carry_on_proposal, comparison_row, decide, may_carry_on, with_intent
from src.engine.decision.strike_candidates import chosen_target, pair_permitted
from src.engine.decision.danger_reading import read_danger
from tests.unit.engine.decision.helpers import FOE, ME, OTHER, fighter, scene, struck
from tests.unit.engine.test_power_judgement import DAY, RULES, templates, world  # noqa: F401 (fixtures)


@pytest.fixture(autouse=True)
def _rules(monkeypatch):
    monkeypatch.setattr("src.engine.decision.danger_reading.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.power_judgement.power_settings", lambda: RULES)
    monkeypatch.setattr("src.engine.decision.decide.power_settings", lambda: RULES)
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: (1.0, 1.0))


def _held_by(entity, update, decision, tick):
    """The one writer, given the decision's winner as the tactical pass gives it."""
    winner = decision.choice.winner
    if winner is None:
        return with_intent(entity, update, None, None, tick)
    return with_intent(entity, update, winner.proposal.action, winner.proposal.subject, tick)


def _calm(me):
    """An average body: half brave, full stamina."""
    return replace(me, identity=replace(me.identity, personality=replace(me.identity.personality, bravery=0.5)),
                   stamina=replace(me.stamina, current=me.stamina.max_stamina))


def _project(entity, kind, objective_kind, *, status=ObjectiveStatus.ACTIVE, score=100.0, quarry=FOE):
    objective = ObjectiveState(id="step", kind=objective_kind, target=str(quarry), target_entity_id=quarry, status=status)
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, score=score, objectives=[objective], active_objective_id="step")
    return replace(entity, strategic=replace(entity.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def _attacked(world, templates, me=None):
    me = struck(_calm(fighter(templates, ME, 10)) if me is None else me, FOE)
    foe = fighter(templates, FOE, 11)
    state = scene(world, me, foe)
    return me, state, read_danger(me, state)


def test_an_average_body_flees_an_equal_attacker_and_holds_that_intent(world, templates):
    me, state, reading = _attacked(world, templates)
    decision = decide(me, state, reading)
    winner = decision.choice.winner.proposal
    assert (winner.action.value, winner.subject.ids, winner.bid) == ("FLEE", (FOE,), pytest.approx(180.0))
    update = _held_by(me, EntityUpdate(entity_id=ME), decision, DAY)
    held = update.task.held_intent_set
    assert (held.action.value, held.subject.ids, held.since_tick, update.task.held_intent_clear) == ("FLEE", (FOE,), DAY, False)


def test_the_same_winner_keeps_its_since_tick_and_writes_nothing(world, templates):
    me, state, reading = _attacked(world, templates)
    first = _held_by(me, EntityUpdate(entity_id=ME), decide(me, state, reading), DAY - 5)
    holding = replace(me, task=replace(me.task, held_intent=first.task.held_intent_set))
    update = EntityUpdate(entity_id=ME)
    assert _held_by(holding, update, decide(holding, state, reading), DAY) is update


def test_a_cornered_body_strikes_its_attacker(world, templates, monkeypatch):
    monkeypatch.setattr(decide_module, "retreat_destination", lambda *a, **k: None)
    me, state, reading = _attacked(world, templates)
    decision = decide(me, state, reading)
    assert decision.choice.winner.proposal.action.value == "STRIKE"
    assert decision.target.id == FOE


def test_a_wall_between_leaves_no_defence_strike_and_flight_is_still_offered(world, templates):
    me = struck(_calm(fighter(templates, ME, 10)), FOE)
    me = replace(me, combat=replace(me.combat, range=2))
    state = scene(world, me, fighter(templates, FOE, 12))
    walled = replace(state, terrain={**state.terrain, (11, 10): "WALL"})
    offered = []
    for ground in (walled, state):
        reading = read_danger(me, ground)
        assert reading.total > 0, "setup: the attacker is a threat"
        offered.append({s.proposal.action for s in decide(me, ground, reading).choice.scored})
    assert offered == [{HeldAction.FLEE}, {HeldAction.FLEE, HeldAction.STRIKE}]


def test_nobody_in_view_clears_a_held_intent(world, templates):
    me, state, reading = _attacked(world, templates)
    holding = replace(me, task=replace(me.task, held_intent=_held_by(me, EntityUpdate(entity_id=ME), decide(me, state, reading), DAY).task.held_intent_set))
    alone = scene(world, holding)
    decision = decide(holding, alone, read_danger(holding, alone))
    assert decision.choice.winner is None
    assert _held_by(holding, EntityUpdate(entity_id=ME), decision, DAY).task.held_intent_clear


def test_a_finished_hunt_names_no_target_and_bids_nothing(world, templates):
    """Open question Q6: a finished objective gives no direction, to the chosen fight or to carrying on."""
    me = _project(_calm(fighter(templates, ME, 10)), GoalKind.HUNGER, ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.RESOLVED)
    me, state, reading = _attacked(world, templates, me)
    assert chosen_target(me) is None
    assert carry_on_proposal(me, reading) is None
    assert decide(me, state, reading).answers.motive_term == 0.0


def test_a_live_hunt_adds_its_score_to_the_strike_and_is_not_also_carried_on(world, templates):
    me = _project(_calm(fighter(templates, ME, 10)), GoalKind.HUNGER, ObjectiveKind.REACH_LOCATION, score=100.0)
    me, state, reading = _attacked(world, templates, me)
    assert carry_on_proposal(me, reading) is None
    assert decide(me, state, reading).answers.motive_term > 0.0


def test_a_retreat_project_is_not_carried_on_under_danger_and_is_with_none(world, templates):
    me = _project(_calm(fighter(templates, ME, 10)), GoalKind.COMBAT_RETREAT, ObjectiveKind.REACH_LOCATION, quarry=None)
    me, state, reading = _attacked(world, templates, me)
    assert carry_on_proposal(me, reading) is None
    alone = scene(world, me)
    assert carry_on_proposal(me, read_danger(me, alone)).bid == pytest.approx(100.0)


def test_one_brain_turn_judges_a_person_threat_once(world, templates, monkeypatch):
    """Open question Q7: the caller reads once and the decision reuses that judgement."""
    calls = []
    real = power_judgement.judge_power

    def counted(observer, other, *a, **k):
        calls.append(other.id)
        return real(observer, other, *a, **k)

    for module in (danger_reading, decide_module, appraisal):
        monkeypatch.setattr(module, "judge_power", counted)
    me, state, reading = _attacked(world, templates)
    decide(me, state, reading, others=())
    assert calls == [FOE]


def test_the_trace_row_names_each_threat_proposal_and_the_winner(world, templates):
    me, state, reading = _attacked(world, templates)
    row = comparison_row(ME, DAY, decide(me, state, reading))
    assert row["threats"] == [{"id": FOE, "standing": "ENGAGED", "band_gap": 0}]
    assert [p["action"] for p in row["proposals"]] == ["FLEE", "STRIKE"]
    assert row["winner"] == "FLEE"


@pytest.mark.parametrize("held_on, other_x, target", [(None, 8, FOE), (OTHER, 9, OTHER)], ids=["nearer", "held"])
def test_of_two_equal_foes_the_nearer_is_struck_and_of_two_in_reach_the_held_one(world, templates, held_on, other_x, target):
    me = struck(_calm(fighter(templates, ME, 10)), FOE, OTHER)
    if held_on is not None:
        me = replace(me, task=replace(me.task, held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (held_on,)), DAY - 5)))
    near, second = fighter(templates, FOE, 11), fighter(templates, OTHER, other_x)
    state = scene(world, me, near, second)
    scored = decide(me, state, read_danger(me, state)).choice.scored
    assert [s.proposal.subject.ids for s in scored if s.proposal.action is HeldAction.STRIKE] == [(target,)]


def test_a_chosen_target_the_law_forbids_is_neither_struck_nor_carried_on(world, templates):
    """Nothing is bid at danger 0: carrying on is withheld while the target is perceived, and the friendly-fire law leaves no strike. What ends the
    project is the engage goal's own rule: its next pass must drop a target it may not attack (step 2.5)."""
    me = _project(_calm(fighter(templates, ME, 10)), GoalKind.COMBAT_ENGAGE, ObjectiveKind.DEFEAT_ENEMY)
    foe = fighter(templates, FOE, 11)
    state = scene(world, me, foe)
    reading = read_danger(me, state)
    assert chosen_target(me) == FOE and not pair_permitted(me, foe, state) and reading.total == 0.0
    assert carry_on_proposal(me, reading) is None
    assert decide(me, state, reading).choice.winner is None


@pytest.mark.parametrize("kind", [GoalKind.GUILD, GoalKind.RECOVER])
def test_a_goal_worth_nothing_now_is_not_carried_on(world, templates, kind):
    for score, carried in ((0.0, False), (1.0, True)):
        me = _project(_calm(fighter(templates, ME, 10)), kind, ObjectiveKind.REACH_LOCATION, score=score, quarry=None)
        me, state, reading = _attacked(world, templates, me)
        assert reading.total > 0, "setup: a comparison is due"
        assert may_carry_on(me, reading) is carried
        assert (carry_on_proposal(me, reading) is not None) is carried


def test_a_project_whose_kind_is_not_a_goal_kind_is_carried_on_at_score_0(world, templates):
    me = _project(_calm(fighter(templates, ME, 10)), "harvesting", ObjectiveKind.REACH_LOCATION, score=0.0, quarry=None)
    me, state, reading = _attacked(world, templates, me)
    assert may_carry_on(me, reading)
