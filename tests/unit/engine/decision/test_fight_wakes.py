"""The events of a fight that hand a body back to its brain (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, step 2.6): a swing
resolving, a hit taken, an engagement just started, and a held STRIKE left with no work. Asked of the scheduler's own predicate."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import ReasonCode
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.skills import SKILL_REGISTRY
from src.core.strategic import GoalKind, ProjectState, ProjectStatus
from src.engine.scheduler import DeterministicScheduler
from tests.unit.engine.decision.helpers import DAY, FOE, ME, OTHER, fighter, scene, struck
from tests.unit.engine.test_power_judgement import templates, world  # noqa: F401 (fixtures)


def _holding(body, target=FOE):
    held = HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (target,)), DAY - 1)
    return replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={}, held_intent=held))


def _tasked(body, payload, work_kind="ENTITY_ACT"):
    return replace(body, task=replace(body.task, work_kind=work_kind, payload=payload, held_intent=None))


def _woken(world, me, *others):
    state = scene(world, me, *others)
    return DeterministicScheduler._is_fight_woken(me, state, me.task.work_kind)


@pytest.mark.parametrize("payload, woken", [
    ({"action": "ATTACK", "target_id": FOE}, False),
    ({"action": "ATTACK", "target_id": FOE, "outcome": "SUCCESS"}, True),
    ({"action": "SKILL", "target_id": FOE, "outcome": "FAILURE", "reason": "TARGET_DODGED"}, True),
    ({"action": "ATTACK", "target_id": FOE, "outcome": "FAILURE", "reason": ReasonCode.INSUFFICIENT_READINESS.value}, False),
])
def test_a_resolved_swing_is_brain_work_and_a_held_one_is_not(world, templates, payload, woken):
    me = _tasked(fighter(templates, ME, 10), payload)
    assert _woken(world, me, fighter(templates, FOE, 11)) is woken


@pytest.mark.parametrize("attacker, woken", [(FOE, False), (OTHER, True)])
def test_a_hit_wakes_a_body_unless_it_is_already_striking_that_attacker(world, templates, attacker, woken):
    me = struck(_holding(fighter(templates, ME, 10)), attacker, ago=1)
    me = replace(me, task=replace(me.task, payload={"action": "ATTACK", "target_id": FOE}))
    assert _woken(world, me, fighter(templates, FOE, 11), fighter(templates, OTHER, 9)) is woken


def test_a_hit_wakes_a_body_that_is_moving(world, templates):
    me = struck(_tasked(fighter(templates, ME, 10), {"reason": "FLEE_THREAT"}, "ENTITY_MOVE"), FOE, ago=1)
    assert _woken(world, me, fighter(templates, FOE, 11)) is True


@pytest.mark.parametrize("foe_x, stepped_ago, alive, woken", [
    (11, None, True, True),   # in reach
    (11, None, False, False),
    (13, 1, True, True),      # its move just ended
    (13, 2, True, False),
    (13, None, True, False),  # idle and out of reach: no way there, or nothing new
])
def test_a_held_strike_with_no_work_wakes_in_reach_or_as_its_move_ends(world, templates, foe_x, stepped_ago, alive, woken):
    me = _holding(fighter(templates, ME, 10))
    stepped = None if stepped_ago is None else DAY - stepped_ago
    me = replace(me, navigation=replace(me.navigation, last_moved_tick=stepped))
    foe = fighter(templates, FOE, foe_x)
    foe = replace(foe, combat=replace(foe.combat, alive=alive))
    assert _woken(world, me, foe) is woken


@pytest.mark.parametrize("from_x, foe_x, stepped_ago, woken", [
    (11, 12, 1, True),   # reached, then walked off on the previous tick
    (11, 12, 2, False),  # walked off earlier: that tick has had its wake
    (13, 14, 1, False),  # moving about where the body never reached it, as beyond a wall
])
def test_a_held_strike_with_no_work_wakes_as_its_target_walks_out_of_reach(world, templates, from_x, foe_x, stepped_ago, woken):
    me = _holding(fighter(templates, ME, 10))
    foe = fighter(templates, FOE, foe_x)
    before = (float(from_x), foe.navigation.position[1])
    foe = replace(foe, navigation=replace(foe.navigation, last_position=before, last_moved_tick=DAY - stepped_ago))
    assert _woken(world, me, foe) is woken


def test_a_refused_swing_waits_for_its_turn(world, templates):
    me = _holding(fighter(templates, ME, 10))
    me = replace(me, navigation=replace(me.navigation, last_failure_reason=ReasonCode.ACTION_NOT_THE_HELD_INTENT.value))
    assert _woken(world, me, fighter(templates, FOE, 11)) is False


@pytest.mark.parametrize("kind, age, woken", [(GoalKind.COMBAT_ENGAGE, 1, True), (GoalKind.COMBAT_ENGAGE, 2, False), (GoalKind.HUNGER, 1, False)])
def test_an_engagement_wakes_the_body_only_on_the_tick_after_it_started(world, templates, kind, age, woken):
    """The tick is the project's own start tick, so a brain that declines is not asked again."""
    me = _tasked(fighter(templates, ME, 10), {"reason": "REGROUP"}, "ENTITY_MOVE")
    project = ProjectState(id="p", kind=kind, status=ProjectStatus.ACTIVE, created_tick=DAY - age)
    me = replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p"))
    assert _woken(world, me, fighter(templates, FOE, 13)) is woken



_WAITING = {"target_id": FOE, "outcome": "FAILURE", "reason": ReasonCode.INSUFFICIENT_READINESS.value}


@pytest.mark.parametrize("reach, foe_x, alive, woken", [
    (1, 11, True, False),  # still adjacent: a wait
    (1, 13, True, True),   # it walked off
    (1, 11, False, True),  # it died
    (5, 13, True, False),  # an archer keeps its swing while the target is in range
    (5, 17, True, True),
])
def test_a_swing_waiting_on_readiness_is_brain_work_once_its_target_left_reach(world, templates, reach, foe_x, alive, woken):
    me = _tasked(fighter(templates, ME, 10), {"action": "ATTACK", **_WAITING})
    me = replace(me, combat=replace(me.combat, range=reach))
    foe = fighter(templates, FOE, foe_x)
    foe = replace(foe, combat=replace(foe.combat, alive=alive))
    assert _woken(world, me, foe) is woken


@pytest.mark.parametrize("foe_x, woken", [(11, False), (13, True)])
def test_a_waiting_skill_is_judged_by_the_skills_own_range(world, templates, foe_x, woken):
    skill_id, skill = next((key, value) for key, value in SKILL_REGISTRY.items() if value.range == 1)
    me = _tasked(fighter(templates, ME, 10), {"action": "SKILL", "skill_id": skill_id, **_WAITING})
    assert skill.range == 1 and _woken(world, me, fighter(templates, FOE, foe_x)) is woken
