"""TCK-20261214-NO-TEST-FOLLOWS-A-REST-HERE-PROJECT-THROUGH-SUSPEND-AND-RESUME-TO-A-BED: one rest-here record through the real kernel, from the tile it was made on, through a
meal that suspends it, to the tile the body resumes it on and then to a bed (ch04, One Live Project per Goal); and the branch where a rest-here record that lost the current
slot is weighed against the project that holds it (`route_live_record`, `_step_at_candidate`)."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Callable

import pytest

from src.ai.goals.live_record_route import orphan_switch_candidate, route_live_record
from src.ai.goals.scorers import RecoverScorer, SleepScorer
from src.core.activity import TICKS_PER_HOUR
from src.core.cognition import KnownPlace, PlaceSign
from src.core.state import AuthoritativeState, BuildingState, ResourceNodeState
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.behavior_consumers import get_kind_properties
from src.engine.known_places import with_known_places
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from tests.helpers.scenario import run_scenario
from tests.unit.engine.lodging_kernel import INN_AT, INN_ID, REACH, hero, kernel

KINDS = ["human", "goblin"]  # two kinds that keep coin, so a bed serves them
NEEDS = {"fatigue": GoalKind.FATIGUE, "recover": GoalKind.RECOVER}
OPEN_GROUND = (20.0, 10.0)  # clear of the inn's doors, so a rest is taken where the body stands
BUSH = ResourceNodeState(id=1, kind="berry_thicket", position=(9.0, 22.0), yields_item="wild_berries", remaining_charges=5, max_charges=5, required_ticks=2)


def _start(species: str, need: str) -> AuthoritativeState:
    """The body up on open ground with no project, no coin and no bed that is a way, at an hour its kind rests: tired (`fatigue`) or badly hurt (`recover`)."""
    body = hero(1, REACH[0], debt=60.0 if need == "fatigue" else 0.0, gold=0, action=None, project=False)
    identity = replace(body.identity, properties={**body.identity.properties, "species_id": species})
    body = replace(body, kind=species, identity=identity)
    if need == "recover":
        body = replace(body, combat=replace(body.combat, hp=20))
    k = kernel([body], beds=1, extra_buildings={INN_ID: BuildingState(id=INN_ID, kind="inn", position=INN_AT, functional=False, beds=1)})
    try:
        properties, _ = get_kind_properties(species)
        return replace(k.state, world_time=(properties.active_peak_hour + 12) % 24 * TICKS_PER_HOUR)
    finally:
        k.shutdown()


def _records(state: AuthoritativeState, need: str) -> list[ProjectState]:
    return [p for p in state.entities[1].strategic.projects.values() if p.kind == NEEDS[need]]


def _objective(project: ProjectState) -> ObjectiveState:
    return next(o for o in project.objectives if o.id == project.active_objective_id)


def _current(state: AuthoritativeState) -> ProjectState | None:
    strategic = state.entities[1].strategic
    return strategic.projects.get(strategic.current_project_id or "")


def _row(need: str) -> Callable[[AuthoritativeState], tuple[Any, ...]]:
    def observe(state: AuthoritativeState) -> tuple[Any, ...]:
        body = state.entities[1]
        rests = tuple((p.id, p.status, p.active_objective_id) for p in _records(state, need))
        return body.navigation.position, body.strategic.current_project_id, body.task.payload.get("action"), rests

    return observe


def _run_until(state: AuthoritativeState, need: str, until: Callable[[AuthoritativeState], bool], ticks: int = 150) -> tuple[AuthoritativeState, tuple[Any, ...]]:
    """The real kernel from `state` until `until` holds: the state there and one row per tick."""
    run = run_scenario(state, ticks=ticks, observe=_row(need), trace=_row(need), until=until)
    assert run.first_tick is not None, f"not reached in {ticks} ticks: {run.trace[-1]}"
    return run.final_state, run.trace


def _rests_where_it_stands(species: str, need: str) -> tuple[AuthoritativeState, ProjectState, tuple[Any, ...]]:
    """The staged body's first rest: the state on the first tick it rests, its record and the rows up to there."""
    state, rows = _run_until(_start(species, need), need,
                             lambda s: bool(_records(s, need)) and s.entities[1].task.payload.get("action") in ("REST", "REST_AWAKE"))
    (record,) = _records(state, need)
    assert _current(state).id == record.id
    assert record.active_objective_id == f"{need}_{REST_HERE_TARGET_ID}"
    assert (_objective(record).target, _objective(record).target_position) == (REST_HERE_TARGET_ID, state.entities[1].navigation.position)
    return state, record, rows


def _with_a_meal_to_walk_to(state: AuthoritativeState) -> AuthoritativeState:
    """A pressing hunger and a berry bush the body knows, some way off."""
    body = state.entities[1]
    body = replace(body, biological=replace(body.biological, hunger=75.0))
    body = with_known_places(body, [KnownPlace("node:1", BUSH.kind, BUSH.position, 1, PlaceSign(food_visible=True))], 8)
    return replace(state, entities={1: body}, resource_nodes={BUSH.id: BUSH})


def _with_a_bed(state: AuthoritativeState) -> AuthoritativeState:
    """The inn opens, and the body has the coin for a bed and knows that its sign shows a rest."""
    body = state.entities[1]
    body = replace(body, inventory=replace(body.inventory, gold=30))
    body = with_known_places(body, [KnownPlace(f"building:{INN_ID}", "inn", INN_AT, 1, PlaceSign(serves=("REST",)))], 8)
    return replace(state, entities={1: body}, buildings={INN_ID: replace(state.buildings[INN_ID], functional=True)})


@pytest.mark.parametrize("need", list(NEEDS))
@pytest.mark.parametrize("species", KINDS)
def test_one_record_goes_from_the_ground_through_a_meal_to_the_new_tile_and_to_a_bed(species: str, need: str) -> None:
    """Rest here, suspended by hunger, a walk and a meal, resumed on the new tile, then the inn opens: one project id throughout, one objective id until the bed."""
    state, record, rows = _rests_where_it_stands(species, need)
    old_tile = state.entities[1].navigation.position

    state, suspended = _run_until(_with_a_meal_to_walk_to(state), need, lambda s: _records(s, need)[0].status == ProjectStatus.SUSPENDED)
    assert str(getattr(_current(state).kind, "value", _current(state).kind)) == "hunger"

    state, resumed = _run_until(state, need, lambda s: _current(s) is not None and _current(s).id == record.id)
    new_tile = state.entities[1].navigation.position
    (again,) = _records(state, need)
    assert new_tile != old_tile
    assert again.status == ProjectStatus.ACTIVE and again.active_objective_id == record.active_objective_id
    assert (_objective(again).target, _objective(again).target_position) == (REST_HERE_TARGET_ID, new_tile)

    state, to_bed = _run_until(_with_a_bed(state), need, lambda s: _objective(_records(s, need)[0]).target == str(INN_ID))
    (bedded,) = _records(state, need)
    assert bedded.id == record.id == _current(state).id
    # The re-point (`repoint_resting_step`) resolves the rest-here objective and gives the same project the bed's objective.
    assert bedded.active_objective_id == f"{need}_{INN_ID}" == state.entities[1].strategic.current_objective_id
    assert {o.id: o.status for o in bedded.objectives} == {record.active_objective_id: ObjectiveStatus.RESOLVED, bedded.active_objective_id: ObjectiveStatus.ACTIVE}

    kept = [(record.id, record.active_objective_id)]
    strayed = next((row for row in [*rows, *suspended, *resumed, *to_bed[:-1]] if row[3] and [(pid, objective) for pid, _, objective in row[3]] != kept), None)
    assert strayed is None, f"a second record, or another objective, before the bed: {strayed}"


@pytest.mark.parametrize("species", KINDS)
def test_a_body_up_with_a_debt_under_the_start_line_ends_the_suspended_rest(species: str) -> None:
    """The control of the sequence: up with a debt of 15, the suspended rest ends as completed and is not taken up again (`rests_finished_up`)."""
    state, record, _ = _rests_where_it_stands(species, "fatigue")
    state, _ = _run_until(_with_a_meal_to_walk_to(state), "fatigue", lambda s: _records(s, "fatigue")[0].status == ProjectStatus.SUSPENDED
                          and s.entities[1].task.payload.get("action") != "REST")
    body = state.entities[1]
    rested = replace(state, entities={1: replace(body, biological=replace(body.biological, sleep_debt=15.0))})

    run = run_scenario(rested, ticks=90, observe=_row("fatigue"), trace=_row("fatigue"))

    (ended,) = _records(run.final_state, "fatigue")
    assert (ended.id, ended.status) == (record.id, ProjectStatus.COMPLETED)
    assert all(row[1] != record.id for row in run.trace), "the ended rest was taken up again"


@pytest.mark.parametrize("asleep", [True, False])
def test_a_rest_set_aside_runs_out_of_time_only_while_the_body_is_up(asleep: bool) -> None:
    """A hungry body that sleeps on under another goal keeps its rest record; the same body up, with a debt over the start line, loses it to the time limit."""
    state, record, _ = _rests_where_it_stands("human", "fatigue")
    body = state.entities[1]
    assert body.task.payload.get("action") == "REST"
    aside = replace(body.strategic.projects[record.id], status=ProjectStatus.SUSPENDED, suspended_since=0)
    task = body.task if asleep else replace(body.task, work_kind="ENTITY_THINK", payload={})
    body = replace(body, task=task, biological=replace(body.biological, sleep_debt=50.0), strategic=replace(body.strategic, projects={aside.id: aside}, current_project_id=None))

    update = StrategicIntelligenceSystem.suspension_expiry_update(body, tick=50 * TICKS_PER_HOUR)

    assert (update is None) if asleep else [p.status for p in update.projects_add_or_update] == [ProjectStatus.ABANDONED]


def _lost_the_current_slot(species: str, need: str, *, held: bool) -> AuthoritativeState:
    """An ACTIVE rest-here record made on another tile, while an errand is the current project: locked against a switch when `held`, else worth nothing."""
    state = replace(_start(species, need), tick=500)
    body = state.entities[1]
    body = replace(body, navigation=replace(body.navigation, position=OPEN_GROUND))
    if need == "fatigue":
        # Tired enough to rest and not pressing (a pressing need takes the switch past any lock, SURV-07); not whole, for above 80% health with no hostile near a lock counts as expired.
        body = replace(body, biological=replace(body.biological, sleep_debt=40.0), combat=replace(body.combat, hp=75))
    rest = ObjectiveState(id=f"{need}_{REST_HERE_TARGET_ID}", kind=ObjectiveKind.REACH_LOCATION, target=REST_HERE_TARGET_ID, target_position=(4.0, 4.0), status=ObjectiveStatus.ACTIVE)
    errand = ObjectiveState(id="errand", kind=ObjectiveKind.REACH_LOCATION, target="errand", target_position=(20.0, 20.0), status=ObjectiveStatus.ACTIVE)
    projects = {
        "p1": ProjectState(id="p1", kind=NEEDS[need], status=ProjectStatus.ACTIVE, objectives=[rest], active_objective_id=rest.id),
        "p2": ProjectState(id="p2", kind=GoalKind.GUILD, status=ProjectStatus.ACTIVE, objectives=[errand], active_objective_id="errand",
                           score=100.0 if held else 0.0, lock_until_tick=600 if held else 0),
    }
    body = replace(body, strategic=replace(body.strategic, projects=projects, current_project_id="p2", current_objective_id="errand"))
    return replace(state, entities={1: body})


@pytest.mark.parametrize("held", [False, True], ids=["won", "lost"])
@pytest.mark.parametrize("need", list(NEEDS))
@pytest.mark.parametrize("species", KINDS)
def test_a_rest_here_record_that_lost_the_current_slot_is_weighed_on_the_bodys_tile(species: str, need: str, held: bool) -> None:
    """The branch of `route_live_record` for an ACTIVE record beside another live current project: no update of its own, and the record, moved to the body's tile
    (`_step_at_candidate`), goes to the switch check (`orphan_switch_candidate`). A won check writes it there; a lost one writes nothing on it."""
    state = _lost_the_current_slot(species, need, held=held)
    body = state.entities[1]
    tile = body.navigation.position
    score = (SleepScorer() if need == "fatigue" else RecoverScorer()).score(body, state)
    assert (score.target_id, score.target_pos) == (REST_HERE_TARGET_ID, tile)

    route = route_live_record(body, score, StrategicIntelligenceSystem.resume_project, state)
    assert route.update is None and route.orphan.id == "p1" and _objective(route.orphan).target_position == tile
    weighed = orphan_switch_candidate(route, body.strategic.projects["p2"], score.utility, state.tick)
    assert (weighed.id, weighed.score) == ("p1", score.utility)

    update = StrategicIntelligenceSystem.evaluate_strategic_intent_with_expiry(state, body, force=True)

    written = {p.id: p for p in update.projects_add_or_update}
    if held:
        assert "p1" not in written and update.current_project_id_set in (None, "p2")
    else:
        assert update.current_project_id_set == "p1"
        assert (written["p1"].active_objective_id, _objective(written["p1"]).target_position) == (f"{need}_{REST_HERE_TARGET_ID}", tile)

