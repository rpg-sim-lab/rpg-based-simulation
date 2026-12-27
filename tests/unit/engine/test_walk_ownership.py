"""TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO: which stored walks the step before movement routing clears, and which it leaves."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content_semantics.faction import are_entities_hostile
from src.content_semantics.relation import RelationContext
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction, HeldIntent
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, TaskComponent
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    end_record,
    supersede_record,
    suspend_record,
)
from src.core.updates import (
    EntityUpdate,
    NavigationUpdate,
    StateUpdate,
    StrategicUpdate,
    TaskUpdate,
)
from src.engine.cadence import SystemCadence
from src.engine.pipeline_phases.movement import MovementPhase
from src.engine.walk_ownership import WalkEndedWithItsGoal, clear_orphaned_walks
from src.systems.strategic import StrategicIntelligenceSystem

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

AT, FAR, OTHER = (10.0, 10.0), (20.0, 10.0), (30.0, 10.0)


def _body(kind="hunger", projects=(), intent=None, move=False, mode=MovementMode.WANDER):
    body = V2EntityBuilder(1).kind("human").location(*AT).combat(hp=20, max_hp=100, alive=True).lifecycle(active=True).build()
    purpose = None if kind is None else TargetPurpose(kind, mode.value)
    task = TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": FAR}) if move else body.task
    return replace(body, navigation=replace(body.navigation, target=FAR, target_purpose=purpose, movement_mode=mode),
                   strategic=replace(body.strategic, projects={p.id: p for p in projects}), task=replace(task, held_intent=intent))


def _project(kind, status=ProjectStatus.ACTIVE):
    return ProjectState(id=f"p_{kind.value}", kind=kind, status=status)


def _run(body, staged=None):
    update = StateUpdate(entity_updates={} if staged is None else {body.id: staged})
    return clear_orphaned_walks(AuthoritativeState(tick=7, seed=42, entities={body.id: body}), update).entity_updates.get(body.id)


def _clears(out):
    return out is not None and out.navigation is not None and bool(out.navigation.target_clear)


@pytest.mark.parametrize("mode", [MovementMode.WANDER, MovementMode.RETREAT, MovementMode.REGROUP])
@pytest.mark.parametrize("kind", ["hunger", "harvesting"])
def test_a_walk_whose_goal_is_not_held_is_cleared_in_any_mode(kind, mode):
    assert _clears(_run(_body(kind, mode=mode)))


@pytest.mark.parametrize("status", [ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED])
def test_a_held_project_of_the_kind_keeps_its_walk(status):
    assert _run(_body(projects=[_project(GoalKind.HUNGER, status)])) is None


@pytest.mark.parametrize("status", [ProjectStatus.COMPLETED, ProjectStatus.ABANDONED])
def test_an_ended_project_keeps_nothing_and_another_kind_neither(status):
    assert _clears(_run(_body(projects=[_project(GoalKind.HUNGER, status), _project(ProjectKind.TRAVEL)])))


@pytest.mark.parametrize("action", list(HeldAction))
def test_any_held_intent_keeps_the_walk(action):
    assert _run(_body(intent=HeldIntent(action, None, 1))) is None


def test_the_intent_the_tick_sets_or_clears_is_the_one_judged():
    held = _body(intent=HeldIntent(HeldAction.FLEE, None, 1))
    cleared = EntityUpdate(entity_id=1, task=TaskUpdate(held_intent_clear=True))
    assert _clears(_run(held, cleared))
    chosen = EntityUpdate(entity_id=1, task=TaskUpdate(held_intent_set=HeldIntent(HeldAction.FLEE, None, 7)))
    assert not _clears(_run(_body(), chosen))


@pytest.mark.parametrize("kind", [None, "none"])
def test_a_walk_with_no_project_is_left_alone(kind):
    assert _run(_body(kind)) is None


def test_a_new_walk_of_the_tick_is_kept_and_a_re_emission_is_not():
    new = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=OTHER, target_purpose_set=TargetPurpose("travel", "WANDER")))
    assert _run(_body(), new) == new
    again = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=FAR, target_purpose_set=TargetPurpose("hunger", "WANDER")))
    out = _run(_body(), again)
    assert _clears(out) and out.navigation.target_set is None


def test_a_held_move_ends_with_its_walk():
    out = _run(_body(move=True))
    assert isinstance(out, WalkEndedWithItsGoal) and _clears(out)
    assert (out.task.work_kind_set, dict(out.task.payload_set)) == ("ENTITY_ACT", {})


@pytest.mark.parametrize("restarted", [True, False])
def test_a_goal_that_ends_and_restarts_in_one_tick_keeps_the_walk(restarted):
    """The step judges the tick-start state, so the swap tick leaves the walk; the next tick it is kept only if a new project of the kind is held."""
    old = _project(GoalKind.HUNGER)
    assert _run(_body(projects=[old])) is None  # the tick of the swap: the old project is still held at tick start
    ended = replace(old, status=ProjectStatus.COMPLETED)
    held = [ended, replace(old, id="p_hunger_2")] if restarted else [ended]
    out = _run(_body(projects=held))
    assert out is None if restarted else _clears(out)


# Every way a project record can stop being the body's goal, and whether the body still holds it then (a suspended one does).
_ENDINGS = {
    "done": (lambda p: replace(p, status=ProjectStatus.COMPLETED), False),
    "abandoned": (lambda p: replace(p, status=ProjectStatus.ABANDONED), False),
    "expired": (lambda p: end_record(suspend_record(p, 0), ProjectStatus.ABANDONED, ProjectEnd.SUSPENSION_EXPIRED, 200), False),
    "superseded": (lambda p: supersede_record(p, 5), False),
    "suspended": (lambda p: suspend_record(p, 0), True),
}


@pytest.mark.parametrize("way", _ENDINGS)
def test_however_the_project_ends_the_flight_goes_on_and_the_errand_walk_ends(way):
    end, still_held = _ENDINGS[way]
    project = end(_project(GoalKind.HUNGER))
    assert _run(_body(projects=[project], intent=HeldIntent(HeldAction.FLEE, None, 1))) is None
    out = _run(_body(projects=[project]))
    assert out is None if still_held else _clears(out)


def test_a_new_purpose_at_the_stored_tile_is_a_new_walk():
    regroup = EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_set=FAR, target_purpose_set=TargetPurpose("none", MovementMode.REGROUP.value)))
    assert _run(_body(), regroup) == regroup
    held_move = _run(_body(move=True), regroup)
    assert held_move == regroup


@pytest.mark.parametrize("cleared", [True, False])
def test_a_walk_cleared_this_tick_offers_no_swap_step(cleared):
    body = _body()
    staged = {1: EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_clear=True))} if cleared else {}
    step = MovementPhase._desired_next_step_for_swap(AuthoritativeState(tick=7, seed=42, entities={1: body}), StateUpdate(entity_updates=staged), body)
    assert (step is None) == cleared


def test_a_clear_on_a_walk_whose_goal_is_held_keeps_its_swap_step():
    body = _body(projects=[_project(GoalKind.HUNGER)])
    staged = {1: EntityUpdate(entity_id=1, navigation=NavigationUpdate(target_clear=True))}
    assert MovementPhase._desired_next_step_for_swap(AuthoritativeState(tick=7, seed=42, entities={1: body}), StateUpdate(entity_updates=staged), body) is not None


def test_two_hostile_bodies_that_both_stop_still_trade_places():
    """Today's behaviour, not a wish: a decision to stop (hold, attack) clears the walk, and the swap still takes the stored target's step."""
    def fighter(eid, faction, at, target):
        body = V2EntityBuilder(eid).kind("human").identity(faction=faction).location(*at).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()
        return replace(body, navigation=replace(body.navigation, target=target, target_purpose=TargetPurpose("combat_engage", MovementMode.PURSUE.value), movement_mode=MovementMode.PURSUE),
                       strategic=replace(body.strategic, projects={"p": _project(GoalKind.COMBAT_ENGAGE)}))

    a, b = fighter(1, Faction.HERO_GUILD, AT, FAR), fighter(2, Faction.MONSTER_HORDE, (11.0, 10.0), (0.0, 10.0))
    state = AuthoritativeState(tick=7, seed=42, entities={1: a, 2: b})
    assert are_entities_hostile(a, b, RelationContext(distance=1.0, combat_engaged=True))
    stop = {eid: EntityUpdate(entity_id=eid, navigation=NavigationUpdate(target_clear=True)) for eid in (1, 2)}
    out = MovementPhase.resolve_position_swaps(state, StateUpdate(entity_updates=stop)).entity_updates
    assert (out[1].new_position, out[2].new_position) == (b.navigation.position, a.navigation.position)


def _adopted(filed, goal=ProjectKind.TRAVEL):
    """The strategic pass (slow path) over a body whose current goal walks to the tile already stored, filed under ``filed``. Returns the purpose it writes."""
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=FAR)
    project = ProjectState(id="p1", kind=goal, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    body = _body(filed, projects=[project])
    body = replace(body, combat=replace(body.combat, hp=100), strategic=replace(body.strategic, current_project_id="p1"))   # unhurt: no retreat competes
    out = StrategicIntelligenceSystem.fused_strategic_pass(AuthoritativeState(tick=5, seed=1, entities={1: body}), StateUpdate(force_full_scan=True),
                                                           cadence=SystemCadence(strategic_intelligence=1))
    nav = out.entity_updates[1].navigation if 1 in out.entity_updates else None
    return None if nav is None else nav.target_purpose_set


@pytest.mark.parametrize("filed", ["hunger", "harvesting"])
def test_a_new_goal_at_the_same_tile_takes_the_walk_over(filed):
    assert _adopted(filed).project_kind == ProjectKind.TRAVEL.value


def test_a_goal_of_the_same_kind_restarted_in_the_clearing_tick_keeps_the_walk():
    """At tick start the walk's goal is done, so the step clears it; the pass stages a new goal of that kind to the same tile and must write it again."""
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, status=ObjectiveStatus.ACTIVE, target_position=FAR)
    restarted = ProjectState(id="p1", kind=GoalKind.HUNGER, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1")
    body = _body(projects=[_project(GoalKind.HUNGER, ProjectStatus.COMPLETED)])
    body = replace(body, combat=replace(body.combat, hp=100))
    staged = EntityUpdate(entity_id=1, strategic=StrategicUpdate(projects_add_or_update=[restarted], current_project_id_set="p1", current_objective_id_set="o1"))
    out = StrategicIntelligenceSystem.fused_strategic_pass(AuthoritativeState(tick=5, seed=1, entities={1: body}), StateUpdate(entity_updates={1: staged}, force_full_scan=True),
                                                           cadence=SystemCadence(strategic_intelligence=1))
    nav = out.entity_updates[1].navigation
    assert nav is not None and (nav.target_set, nav.target_purpose_set) == (FAR, body.navigation.target_purpose)


@pytest.mark.parametrize("filed", [None, "travel"])
def test_a_walk_with_no_purpose_or_the_goals_own_is_not_rewritten(filed):
    assert _adopted(filed) is None
