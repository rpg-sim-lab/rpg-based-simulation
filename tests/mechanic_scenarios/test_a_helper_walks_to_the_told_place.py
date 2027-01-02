"""Real kernel, default flags, by day: a body that agreed to help walks to the place it was told of, never to the asker, and weighs that walk against its own needs.

The asker stands 13 tiles from the helper, badly wounded, with a walk of its own to a place. Two kinds that can ask are staged."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Callable, Optional, Tuple

import pytest

from src.content.actions import action_row
from src.core.arrival import has_arrived
from src.core.builder import V2EntityBuilder
from src.core.creature_cards import card_of
from src.core.state import AuthoritativeState, EntityState, ItemStack, RegionState
from src.core.strategic import (
    ContractStatus,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.engine.agreed_task_phase import can_be_told
from src.engine.executor import ConcurrentExecutionAdapter, LocalSequentialExecutor
from src.engine.worker_manager import WorkerManager
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import ScenarioRun, run_scenario, run_with_control

SEED = 42
ASKER, HELPER, ENEMY = 1, 2, 3
ASKER_AT = (5.0, 5.0)
HELPER_AT = (18.0, 5.0)
PLACE = (18.0, 18.0)
NEW_PLACE = (30.0, 14.0)
AWAY_PLACE = (5.0, 20.0)
BODY_IN_SIGHT = (18.0, 12.0)
BODY_OUT_OF_SIGHT = (500.0, 500.0)
ENEMY_AT = (12.0, 14.0)
KINDS = ["HERO", "wolf"]
LAND = RegionState(id="land", name="Land", bounds=(0, 0, 60, 60))


@dataclass(frozen=True)
class Seen:
    """What one tick left behind."""

    tick: int
    helper_at: Tuple[float, float]
    asker_at: Tuple[float, float]
    helper_project: Optional[str]
    walk: Optional[ObjectiveState]
    held: int
    helper_contracts: int
    agreements: Tuple[ContractStatus, ...]
    banded: bool
    food: int


def _walk_project(objective: ObjectiveState) -> ProjectState:
    return ProjectState(id="errand", kind=ProjectKind.COMBAT, objectives=[objective], active_objective_id=objective.id,
                        lock_until_tick=10_000, score=2.9)


def _errand(place: Tuple[float, float]) -> ObjectiveState:
    return ObjectiveState(id="errand_step", kind=ObjectiveKind.REACH_LOCATION, target="errand", target_position=place)


def _with_walk(body: EntityState, objective: ObjectiveState) -> EntityState:
    project = _walk_project(objective)
    return replace(body, strategic=replace(body.strategic, projects={**body.strategic.projects, project.id: project},
                                           current_project_id=project.id, current_objective_id=objective.id))


def _body(entity_id: int, kind: str, at: Tuple[float, float], *, hp: int = 100) -> EntityState:
    body = V2EntityBuilder(entity_id).kind(kind).location(*at).combat(hp=100, max_hp=100).lifecycle(active=True).build()
    return replace(body, combat=replace(body.combat, hp=hp))


def _state(kind: str, *, asker_hp: int = 20) -> AuthoritativeState:
    asker = _with_walk(_body(ASKER, kind, ASKER_AT, hp=asker_hp), _errand(PLACE))
    helper = _body(HELPER, kind, HELPER_AT)
    helper = replace(helper, inventory=replace(helper.inventory, items=[ItemStack("raw_meat", 3)]))
    # A walking body in no region asks for a guide, so the land is one region: only the asker's wounds make it ask.
    return AuthoritativeState(entities={ASKER: asker, HELPER: helper}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME, regions={LAND.id: LAND})


def _seen(state: AuthoritativeState) -> Seen:
    asker, helper = state.entities[ASKER], state.entities[HELPER]
    current = helper.strategic.projects.get(helper.strategic.current_project_id or "")
    walk = None
    if current is not None and current.kind == GoalKind.AGREED_TASK:
        walk = next((o for o in current.objectives if o.id == current.active_objective_id), None)
    return Seen(state.tick, helper.navigation.position, asker.navigation.position, None if current is None else current.id, walk,
                len(helper.strategic.agreed_tasks), len(helper.strategic.contracts),
                tuple(c.status for _, c in sorted(asker.strategic.contracts.items())), helper.identity.group_id is not None,
                sum(stack.quantity for stack in helper.inventory.items if stack.item_id == "raw_meat"))


def _walk_records(state: AuthoritativeState) -> Tuple[ProjectState, ...]:
    return tuple(p for _, p in sorted(state.entities[HELPER].strategic.projects.items()) if p.kind == GoalKind.AGREED_TASK)


def _staged_apart(state: AuthoritativeState, _arm: str = "treatment") -> bool:
    asker, helper = state.entities[ASKER], state.entities[HELPER]
    return can_be_told(state, asker, helper) and abs(helper.navigation.position[0] - asker.navigation.position[0]) == 13.0


def _run(state: AuthoritativeState, ticks: int, *, until: Optional[Callable[[AuthoritativeState], bool]] = None, **options: Any) -> ScenarioRun:
    return run_scenario(state, ticks=ticks, observe=_walk_records, trace=_seen, until=until, seed=SEED, **options)


def _until_setting_out(state: AuthoritativeState) -> ScenarioRun:
    """Run until the helper's current project is the walk to the told place."""
    run = _run(state, 40, until=lambda s: _seen(s).walk is not None)
    assert run.first_tick is not None, "the helper never set out"
    return run


@pytest.mark.parametrize("route", ["local", "worker"])
@pytest.mark.parametrize("kind", KINDS)
def test_the_helper_walks_to_the_told_place_and_not_to_the_asker(kind: str, route: str) -> None:
    """A wounded asker's helper walks to the told place and joins the band within 10 tiles; a healthy asker gets no help and no walk (control)."""
    managers = []

    def executor() -> Any:
        if route == "local":
            return LocalSequentialExecutor()
        managers.append(WorkerManager(max_workers=2, use_processes=False))
        return ConcurrentExecutionAdapter(managers[-1])

    try:
        runs = run_with_control(lambda: _state(kind), ticks=100, observe=_walk_records, trace=_seen, stage_treatment=lambda s: s,
                                stage_control=lambda s: _state(kind, asker_hp=100), check_setup=_staged_apart, executor=executor)
    finally:
        for manager in managers:
            manager.shutdown()

    trace = runs.treatment.trace
    walking = [t for t in trace if t.walk is not None]
    assert walking, "the helper never took up the walk"
    assert {t.walk.target_position for t in walking} == {PLACE}
    assert all(t.walk.target_entity_id is None and t.walk.target != str(ASKER) for t in walking)
    assert all(t.walk.target_position != t.asker_at for t in walking[:1])
    assert any(has_arrived(t.helper_at, PLACE) for t in trace)
    (record,) = runs.treatment.observed
    assert record.status == ProjectStatus.COMPLETED
    assert [(o.target_position, o.target_entity_id) for o in record.objectives] == [(PLACE, None)]
    assert trace[-1].held == 0
    assert all(t.helper_contracts == 0 and len(t.agreements) <= 1 for t in trace)
    assert any(t.banded for t in trace), "no band formed although both walked to one place"

    assert [(t.tick, t.agreements, t.held) for t in runs.control.trace if t.agreements or t.held or t.walk][:2] == []
    assert not any(has_arrived(t.helper_at, PLACE) for t in runs.control.trace)
    assert runs.control.observed == ()


def _starving_as_it_would_set_out(kind: str, *, food: int) -> Tuple[ScenarioRun, AuthoritativeState]:
    """The fed helper's run to setting out, and the same scene one tick before that goal pass with the helper starving and carrying ``food`` pieces of meat."""
    fed = _until_setting_out(_state(kind))
    before = _run(_state(kind), 40, until=lambda s: s.tick == fed.first_tick - 1)
    assert before.trace[-1].held == 1 and before.trace[-1].walk is None
    helper = before.final_state.entities[HELPER]
    helper = replace(helper, biological=replace(helper.biological, hunger=95.0),
                     inventory=replace(helper.inventory, items=[ItemStack("raw_meat", food)] if food else []))
    return fed, replace(before.final_state, entities={**before.final_state.entities, HELPER: helper})


@pytest.mark.parametrize("kind", KINDS)
def test_a_starving_helper_with_food_has_eaten_before_its_first_step(kind: str) -> None:
    """A meal from the bag takes no goal of its own: the starving helper has eaten by its first step; the fed one steps off with its bag whole."""
    fed, hungry = _starving_as_it_would_set_out(kind, food=3)

    starving = _run(hungry, 3 * action_row("eat").ticks + 30, until=lambda s: _seen(s).helper_at != HELPER_AT)

    assert fed.trace[-1].food == 3
    assert starving.first_tick is not None, "the starving helper never stepped"
    assert starving.trace[-1].food < 3
    assert starving.trace[-1].held == 1, "the task ran out while it ate"


# Only the wolf: on this bare land a human with an empty bag has no way to a meal at all (it takes up no hunger goal even with no task), so nothing competes with the walk.
@pytest.mark.parametrize("kind", ["wolf"])
def test_hunger_with_a_way_to_a_meal_is_chosen_over_the_walk(kind: str) -> None:
    """A starving helper with an empty bag and a way to food takes up its hunger instead of the walk to the told place."""
    _fed, hungry = _starving_as_it_would_set_out(kind, food=0)

    starving = _run(hungry, 6)

    assert all(t.walk is None and t.held == 1 for t in starving.trace), "the walk beat starvation"
    assert "hunger" in str(starving.trace[-1].helper_project)


def _asker_dies(state: AuthoritativeState, *, body_at: Tuple[float, float]) -> AuthoritativeState:
    asker = state.entities[ASKER]
    dead = replace(asker, combat=replace(asker.combat, alive=False, hp=0), navigation=replace(asker.navigation, position=body_at, target=None))
    return replace(state, entities={**state.entities, ASKER: dead})


def _trust(state: AuthoritativeState) -> Tuple[Any, Any]:
    card = card_of(state.entities[HELPER].social, ASKER)
    return card.trust, (card.feeling, card.familiarity, card.role, card.renewed_tick)


@pytest.mark.parametrize("seen_dead", [True, False])
@pytest.mark.parametrize("kind", KINDS)
def test_the_asker_dies_while_the_helper_is_on_its_way(kind: str, seen_dead: bool) -> None:
    """The agreement is CANCELLED on the next tick with trust unchanged; a helper that sees the body drops the walk at once, else when it arrives."""
    # The asker walks off to the side, so no band has formed by the time the helper sets out.
    state = _state(kind)
    state = replace(state, entities={**state.entities, ASKER: _with_walk(state.entities[ASKER], _errand(AWAY_PLACE))})
    setting_out = _until_setting_out(state).final_state
    assert not _seen(setting_out).banded
    staged = _asker_dies(setting_out, body_at=BODY_IN_SIGHT if seen_dead else BODY_OUT_OF_SIGHT)
    trust = _trust(staged)

    after = _run(staged, 80, until=lambda s: _walk_records(s)[-1].status == ProjectStatus.COMPLETED)

    assert after.trace[0].agreements == (ContractStatus.CANCELLED,)
    assert _trust(after.final_state) == trust
    assert after.first_tick is not None, "the walk never ended"
    assert after.trace[-1].held == 0
    if seen_dead:
        assert after.trace[0].held == 0
        assert not has_arrived(after.trace[-1].helper_at, AWAY_PLACE)
    else:
        assert after.trace[0].held == 1
        assert has_arrived(after.trace[-1].helper_at, AWAY_PLACE)


@pytest.mark.parametrize("kind", KINDS)
def test_a_moved_task_re_points_the_same_project(kind: str) -> None:
    """The asker's place moves while the two see each other: the helper's own project follows it."""
    setting_out = _until_setting_out(_state(kind)).final_state
    before = _seen(setting_out)
    asker = _with_walk(setting_out.entities[ASKER], _errand(NEW_PLACE))
    staged = replace(setting_out, entities={**setting_out.entities, ASKER: asker})

    after = _run(staged, 30, until=lambda s: (w := _seen(s).walk) is not None and w.target_position == NEW_PLACE)

    assert after.first_tick is not None, "the walk never moved"
    assert after.trace[-1].helper_project == before.helper_project
    assert after.trace[-1].walk.id == before.walk.id
    assert len(after.observed) == 1


@pytest.mark.parametrize("kind", KINDS)
def test_a_task_that_names_an_enemy_sends_the_helper_to_the_told_tile(kind: str) -> None:
    """The asker's task is to defeat a body: the helper is told where it is and walks to that tile, naming no body."""
    state = _state(kind)
    hunt = ObjectiveState(id="errand_step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(ENEMY), target_position=ENEMY_AT, target_entity_id=ENEMY)
    enemy = _body(ENEMY, "goblin", ENEMY_AT)
    staged = replace(state, entities={**state.entities, ASKER: _with_walk(state.entities[ASKER], hunt), ENEMY: enemy})

    run = _until_setting_out(staged)

    walk = run.trace[-1].walk
    assert walk.target_entity_id is None
    assert walk.target != str(ENEMY)
    assert walk.target_position == ENEMY_AT
