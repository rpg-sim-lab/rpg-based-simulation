"""Who the scored brain may strike and who it chose to fight (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). Nothing calls it yet."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.decision_settings import decision_settings
from src.core.fight import FightOpponent, FightRecord
from src.core.held_intent import HeldAction
from src.core.state import LifeStage
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision import motive, strike_candidates
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import decide
from src.engine.decision.motive import engage_motive
from src.engine.decision.strike_candidates import (
    chosen_target,
    may_start_on,
    pair_permitted,
)
from tests.unit.engine.decision.helpers import FOE, ME, fighter, scene, struck
from tests.unit.engine.test_power_judgement import templates, world  # noqa: F401 (fixtures)


def _with_project(entity, kind, objective_kind, *, status=ObjectiveStatus.ACTIVE, target=FOE, score=50.0):
    objective = ObjectiveState(id="step", kind=objective_kind, target=str(target), target_entity_id=target, status=status)
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, score=score, objectives=[objective], active_objective_id="step")
    return replace(entity, strategic=replace(entity.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


@pytest.mark.parametrize("kind, objective_kind, status, expected", [
    (GoalKind.COMBAT_ENGAGE, ObjectiveKind.DEFEAT_ENEMY, ObjectiveStatus.ACTIVE, FOE),
    (GoalKind.HUNGER, ObjectiveKind.REACH_LOCATION, ObjectiveStatus.ACTIVE, FOE),
    (GoalKind.HARVESTING, ObjectiveKind.REACH_LOCATION, ObjectiveStatus.ACTIVE, None),
    (GoalKind.HUNGER, ObjectiveKind.REACH_LOCATION, ObjectiveStatus.RESOLVED, None),
    (GoalKind.COMBAT_ENGAGE, ObjectiveKind.DEFEAT_ENEMY, ObjectiveStatus.FAILED, None),
], ids=["engage", "hunt", "not_a_fight", "finished_hunt", "failed_engage"])
def test_the_chosen_target_is_read_off_a_live_objective(world, templates, kind, objective_kind, status, expected):
    me = _with_project(fighter(templates, ME, 10), kind, objective_kind, status=status)
    assert chosen_target(me) == expected


def test_a_body_that_cannot_eat_me_may_always_be_started_on(world, templates):
    me, other = fighter(templates, ME, 10), fighter(templates, FOE, 11)
    assert may_start_on(me, other, scene(world, me, other), band_gap=-2)


@pytest.mark.parametrize("band_gap, taken, allowed", [(1, 0, True), (0, 0, False), (-1, 0, False), (-1, 3, True)], ids=["weaker", "tie", "stronger", "it_bit_me"])
def test_one_that_could_eat_me_is_started_on_only_when_weaker_or_after_it_hurt_me(world, templates, monkeypatch, band_gap, taken, allowed):
    monkeypatch.setattr(strike_candidates, "can_eat", lambda eater, body: eater.id == FOE)
    record = FightRecord((FightOpponent(FOE, 1, None, taken=taken),), started_tick=0, last_blow_tick=0, own_level=1, own_band=None)
    me, other = fighter(templates, ME, 10), fighter(templates, FOE, 11)
    me = replace(me, combat=replace(me.combat, fight_record=record))
    assert may_start_on(me, other, scene(world, me, other), band_gap=band_gap) is allowed


def test_permission_does_not_depend_on_the_distance(world, templates):
    me, other = struck(fighter(templates, ME, 10), FOE), fighter(templates, FOE, 17)
    assert pair_permitted(me, other, scene(world, me, other))


def test_the_engage_motive_is_the_engage_goals_own_base_score(world, templates):
    from src.ai.goals.scorers import CombatEngageScorer

    def at(body, people):
        return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": people}))

    me = at(fighter(templates, ME, 10, known=(FOE,)), "town_council")
    foe = at(fighter(templates, FOE, 13, band=0), "goblin_warband")
    assert CombatEngageScorer().score(me, scene(world, me, foe)).utility == pytest.approx(engage_motive(me))


@pytest.mark.parametrize("stage, share", [(LifeStage.CHILD, 0.2), (LifeStage.ADULT, 1.0), (LifeStage.ELDER, 0.5)], ids=["child", "adult", "elder"])
def test_the_wish_to_start_a_fight_is_turned_down_by_life_stage(world, templates, stage, share):
    adult = fighter(templates, ME, 10)
    adult = replace(adult, identity=replace(adult.identity, life_stage=LifeStage.ADULT))
    body = replace(adult, identity=replace(adult.identity, life_stage=stage))
    assert engage_motive(adult) > 0
    assert engage_motive(body) == pytest.approx(share * engage_motive(adult))


def test_the_data_row_moves_the_engage_goals_score_and_the_chosen_fights_bid(world, templates, monkeypatch):
    from src.ai.goals.scorers import CombatEngageScorer

    def at(body, people):
        return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": people}))

    project = _with_project(fighter(templates, ME, 10, known=(FOE,)), GoalKind.COMBAT_ENGAGE, ObjectiveKind.DEFEAT_ENEMY)
    me, foe = at(project, "town_council"), at(fighter(templates, FOE, 13, band=0), "goblin_warband")
    state = scene(world, me, foe)

    def scores():
        decision = decide(me, state, read_danger(me, state))
        (strike,) = [s for s in decision.choice.scored if s.proposal.action is HeldAction.STRIKE]
        return CombatEngageScorer().score(me, state).utility, strike.proposal.bid

    goal, act = scores()
    rules = decision_settings()
    monkeypatch.setattr(motive, "decision_settings", lambda: replace(rules, engage_motive_base=rules.engage_motive_base + 10))
    assert scores() == (pytest.approx(goal + 10), pytest.approx(act + 10))
