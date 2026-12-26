"""A RESOLVED or FAILED objective gives no direction (`gives_direction`), and a lodger keeps its bed and gets its walk back (TCK-20261122 flight Step A, change 1; ch04 goal lifecycle, 2.155)."""
from dataclasses import replace

import pytest

from src.core.group_record import GroupRecord
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    gives_direction,
)
from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate, TaskUpdate
from src.domains.adventure.mapper import RouteToProjectMapper
from src.domains.adventure.schema import RouteFamily
from src.engine import lodging
from src.engine.lodging import is_lodged, place_leavers
from src.engine.tactical_objective import pursue_objective
from src.engine.tactical_rest import _fatigue_target
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel, run

FAR = (25.0, 25.0)


def _resolver(state, obj):
    return obj.target_position or INN_AT, None, None


def _with_project(entity, status, project_status=ProjectStatus.ACTIVE, kind=GoalKind.FATIGUE, pid="p1", current=True):
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=str(INN_ID), target_position=FAR, status=status)
    project = ProjectState(id=pid, kind=kind, status=project_status, objectives=[objective], active_objective_id="o1")
    strategic = replace(entity.strategic, projects={**entity.strategic.projects, pid: project})
    if current:
        strategic = replace(strategic, current_project_id=pid, current_objective_id="o1")
    return replace(entity, strategic=strategic)


@pytest.mark.parametrize("status,expected", [(ObjectiveStatus.UNRESOLVED, True), (ObjectiveStatus.ACTIVE, True), (ObjectiveStatus.RESOLVED, False), (ObjectiveStatus.FAILED, False)])
def test_only_a_finished_objective_gives_no_direction(status, expected):
    assert gives_direction(ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, status=status)) is expected


@pytest.mark.parametrize("status,walks", [(ObjectiveStatus.ACTIVE, True), (ObjectiveStatus.RESOLVED, False), (ObjectiveStatus.FAILED, False)])
def test_a_finished_objective_gives_no_step_and_no_rest_walk(status, walks):
    subject = _with_project(hero(1, REACH[0], action=None, project=False), status)
    k = kernel([subject])
    try:
        step = pursue_objective(k._state, subject, [], _resolver)
        assert (step is not None and step.navigation is not None and step.navigation.target_set == FAR) if walks else step is None
        assert _fatigue_target(k._state, subject) == ((True, FAR) if walks else (False, None))
    finally:
        k.shutdown()


def test_an_adventure_route_objective_written_unresolved_is_still_walked():
    project, objective = RouteToProjectMapper().map_to_states(family=RouteFamily.SCOUT_LOCATION, entity_id=1, target="ruin", target_pos=FAR, tick=1, score=1.0)
    assert objective.status == ObjectiveStatus.UNRESOLVED
    subject = hero(1, REACH[0], action=None, project=False)
    subject = replace(subject, strategic=replace(subject.strategic, projects={project.id: replace(project, objectives=[objective], active_objective_id=objective.id)},
                                                 current_project_id=project.id, current_objective_id=objective.id))
    k = kernel([subject])
    try:
        step = pursue_objective(k._state, subject, [], _resolver)
        assert step is not None and step.navigation is not None and step.navigation.target_set == FAR
    finally:
        k.shutdown()


def test_a_grouped_lodger_far_from_its_anchor_stays_in_bed_until_rested_and_is_charged_once():
    """Without the lodged REST re-issue the group's cohesion step takes an unrested body out of bed, and the walk back charges it again."""
    member = hero(1, REACH[0], debt=8.0)
    member = replace(member, identity=replace(member.identity, group_id=1))
    leader = hero(2, FAR, debt=0.0, action=None, project=False)
    leader = replace(leader, identity=replace(leader.identity, group_id=1))
    k = kernel([member, leader], beds=1)
    try:
        object.__setattr__(k._state, "groups", {1: GroupRecord(id=1, leader_id=2, member_ids={1, 2}, anchor=FAR, cohesion_radius=3.0)})
        history = run(k, 3)
        assert is_lodged(k._state.entities[1])
        charged_to = k._state.entities[1].inventory.gold
        history += run(k, 120)
        lodged = [s[1][1] is not None for _, s in history[2:]]
        left = lodged.index(False)   # it does leave in the end
        assert history[2 + left][1][1][3] <= 6.0, f"left unrested: {history[2 + left]}"
        assert history[2 + left - 1][1][1][2] == charged_to
        assert not any(lodged[left:]), "walked back to the bed"
    finally:
        k.shutdown()


def _lodged(project_status=ProjectStatus.ACTIVE, objective_status=ObjectiveStatus.RESOLVED, current=True, functional=True):
    subject = _with_project(hero(1, INN_AT, project=False), objective_status, project_status, current=current)
    subject = replace(subject, navigation=replace(subject.navigation, lodged_in=INN_ID))
    k = kernel([subject], beds=2)
    if not functional:
        state = k._state
        object.__setattr__(state, "buildings", {**state.buildings, INN_ID: replace(state.buildings[INN_ID], functional=False)})
    return k


def _leave(state, strategic=None):
    """The leave step for subject 1, woken by something that outranks sleep (it eats elsewhere: a WORK task stands for any action that does not keep lodging)."""
    update = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "WORK"}), strategic=strategic)
    return place_leavers(state, StateUpdate(entity_updates={1: update})).entity_updates[1]


def _written(update):
    return [] if update.strategic is None else update.strategic.projects_add_or_update


@pytest.mark.parametrize("project_status,current", [(ProjectStatus.ACTIVE, True), (ProjectStatus.SUSPENDED, False), (ProjectStatus.ACTIVE, False)])
def test_a_lodger_leaving_unrested_gets_its_walk_back(project_status, current):
    k = _lodged(project_status, current=current)
    try:
        written = _written(_leave(k._state))
        assert [(p.status, p.objectives[0].status) for p in written] == [(project_status, ObjectiveStatus.ACTIVE)]
    finally:
        k.shutdown()


def test_the_lodged_state_itself_keeps_the_objective_resolved():
    k = _lodged()
    try:
        stays = place_leavers(k._state, StateUpdate(entity_updates={}))
        assert _written(stays.entity_updates.get(1) or EntityUpdate(entity_id=1)) == []
    finally:
        k.shutdown()


def test_a_lodger_with_a_resolved_rest_objective_is_given_its_rest_again():
    k = _lodged()
    try:
        step = pursue_objective(k._state, k._state.entities[1], [], _resolver)
        assert step is not None and step.task.payload_set["action"] == "REST" and step.navigation is None
    finally:
        k.shutdown()


@pytest.mark.parametrize("staged_status", [ProjectStatus.COMPLETED, ProjectStatus.ABANDONED])
def test_a_project_ended_earlier_in_the_same_tick_is_not_overwritten(staged_status):
    k = _lodged()
    try:
        ended = replace(k._state.entities[1].strategic.projects["p1"], status=staged_status)
        written = _written(_leave(k._state, StrategicUpdate(projects_add_or_update=[ended], current_project_id_set="")))
        assert [p.status for p in written] == [staged_status]
    finally:
        k.shutdown()


def test_a_project_suspended_earlier_in_the_same_tick_stays_suspended():
    k = _lodged()
    try:
        suspended = replace(k._state.entities[1].strategic.projects["p1"], status=ProjectStatus.SUSPENDED)
        written = _written(_leave(k._state, StrategicUpdate(projects_add_or_update=[suspended], current_project_id_set="p2")))
        assert (written[-1].status, written[-1].objectives[0].status) == (ProjectStatus.SUSPENDED, ObjectiveStatus.ACTIVE)
    finally:
        k.shutdown()


@pytest.mark.parametrize("project_status,current", [(ProjectStatus.ACTIVE, True), (ProjectStatus.SUSPENDED, False)])
def test_an_ejected_lodger_gets_no_walk_back_and_its_project_ends_way_closed(project_status, current):
    k = _lodged(project_status, current=current, functional=False)
    try:
        out = _leave(k._state)
        assert [(p.status, p.ended_by, p.objectives[0].status) for p in _written(out)] == [(ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED, ObjectiveStatus.RESOLVED)]
        assert out.strategic.current_project_id_set == ("" if current else None)
    finally:
        k.shutdown()


def test_an_ejected_lodger_that_switched_project_this_tick_keeps_the_new_current_project():
    k = _lodged(functional=False)
    try:
        suspended = replace(k._state.entities[1].strategic.projects["p1"], status=ProjectStatus.SUSPENDED)
        out = _leave(k._state, StrategicUpdate(projects_add_or_update=[suspended], current_project_id_set="p2"))
        assert out.strategic.current_project_id_set == "p2" and _written(out)[-1].ended_by == ProjectEnd.WAY_CLOSED
    finally:
        k.shutdown()


def test_a_blocked_exit_writes_nothing(monkeypatch):
    monkeypatch.setattr(lodging, "leave_tile", lambda *a, **k: None)
    k = _lodged()
    try:
        assert _written(_leave(k._state)) == []
    finally:
        k.shutdown()


@pytest.mark.parametrize("slow_path", [False, True])
def test_a_leaver_blocked_last_tick_is_given_no_walk_target_for_the_leave_step_to_drop(slow_path):
    """rpg-planner 2026-12-23: a lodged body cannot walk, so the pass writes it no target for what it carries and the drop count stays zero. A held blocker record takes the slow pass."""
    from src.core.inventory import ItemStack
    from src.core.strategic import BlockerKind, BlockerState
    k = _lodged()
    try:
        state = k._state
        subject = state.entities[1]
        object.__setattr__(subject, "inventory", replace(subject.inventory, items=[ItemStack(item_id="wood", quantity=1)]))
        object.__setattr__(subject, "task", replace(subject.task, payload={"action": "WORK"}))
        if slow_path:
            blocker = BlockerState(id="b1", kind=next(iter(BlockerKind)), subject="gold", resolved=True)
            object.__setattr__(subject, "strategic", replace(subject.strategic, blockers={blocker.id: blocker}))
        update = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(entity_updates={}))
        assert place_leavers(state, update).rejections_delta.get("LODGER_TARGET_DROPPED") is None
    finally:
        k.shutdown()
