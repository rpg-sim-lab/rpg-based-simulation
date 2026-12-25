"""TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING: no body walks to the centre of a dangerous region to stabilise it (Bible 04 section 2a).

Two kinds that differ in the property the retired goal did not read: a `town_council` townsperson, whom the pass's hazard hurts, with a known harvest node beside it; and a
`goblin_warband` goblin at the edge of its camp, whose land does not hurt it, with nothing in view. Each is alone in its compiled world. The townsperson takes the harvest.
What the goblin does instead is not this rule's: only what it does not do is asserted, and each tick's tile is kept for the failure message.

Control: a deleted goal cannot be switched back on, so the control is this file run on the tree before the change, where the first two cases fail (the recorded result is in
the ticket). The third case is an old save: a body holding a live stabilize project is saved, restored and run.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, NamedTuple

import pytest

from src.content.perception_settings import perception_settings
from src.content_semantics.faction import get_faction_id_str
from src.core.cognition import KnownPlace
from src.core.species import species_of
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.engine import known_places
from tests.helpers.clock import DAWN_WORLD_TIME
from tests.helpers.scenario import Stage, compile_world, empty_inventories, run_scenario
from tests.helpers.staging import at, at_time, place_food, stage, with_needs
from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("mechanic_scenario")]

TICKS = 60


class Scene(NamedTuple):
    state: AuthoritativeState
    body_id: int
    centre: tuple[float, float]


def _body_of(state: AuthoritativeState, species: str, faction: str) -> int:
    return min(i for i, e in state.entities.items() if species_of(e) == species and get_faction_id_str(e) == faction and e.combat.alive)


def _centre(state: AuthoritativeState, region_id: str) -> tuple[float, float]:
    x0, y0, x1, y1 = state.regions[region_id].bounds
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0


def _alone(body_id: int) -> Stage:
    """The one body, knowing no place, in a world with nothing standing in it."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        spatial = body.cognition.memory.spatial
        memory = replace(body.cognition.memory, spatial=known_places.forget(spatial, list(spatial.known_places)))
        body = replace(body, cognition=replace(body.cognition, memory=memory))
        return replace(state, entities={body_id: body}, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={})
    return apply


def _knows_the_node(body_id: int) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        settings = perception_settings()
        (node,) = state.resource_nodes.values()
        place = KnownPlace(f"node:{node.id}", node.kind, node.position, state.tick, known_places.node_sign(node, settings))
        body = known_places.with_known_places(state.entities[body_id], [place], settings.known_places_per_kind)
        return replace(state, entities={body_id: body})
    return apply


def _townsperson() -> Scene:
    state = compile_world("highland_traverse")
    body_id = _body_of(state, "human", "town_council")
    staged = stage(_alone(body_id), empty_inventories, at(body_id, (88.0, 100.0)), with_needs(body_id, hunger=0.0, sleep_debt=0.0),
                   at_time(DAWN_WORLD_TIME), place_food("iron_vein", (87.0, 100.0), 5, world_id="highland_traverse"), _knows_the_node(body_id))(state)
    region = staged.regions["mountain_pass_zone"]
    assert region.hazard_level > 1.0 and staged.entities[body_id].navigation.region_id == region.id, "setup: the townsperson stands in a land hazard above 1.0"
    return Scene(staged, body_id, _centre(staged, region.id))


def _goblin(hunger: float = 0.0) -> Scene:
    state = compile_world("frontier_living_world")
    body_id = _body_of(state, "goblin", "goblin_warband")
    staged = stage(_alone(body_id), at(body_id, (107.0, 35.0)), with_needs(body_id, hunger=hunger, sleep_debt=0.0), at_time(DAWN_WORLD_TIME))(state)
    region = staged.regions["goblin_camp_edge"]
    assert region.hazard_level > 1.0 and staged.entities[body_id].navigation.region_id == region.id, "setup: the goblin stands in its hazardous camp"
    return Scene(staged, body_id, _centre(staged, region.id))


def _watch(scene: Scene, state: AuthoritativeState, ticks: int = TICKS) -> list[Any]:
    """Per tick: (tile, current project kind or None, navigation target)."""
    def read(s: AuthoritativeState) -> tuple[Any, Any, Any]:
        body = s.entities[scene.body_id]
        project = body.strategic.projects.get(body.strategic.current_project_id or "")
        target = body.navigation.target
        return tuple(body.navigation.position), None if project is None else project.kind, None if target is None else tuple(target)

    trace = list(run_scenario(state, ticks=ticks, observe=lambda _: None, trace=read).trace)
    who = species_of(scene.state.entities[scene.body_id])
    for tick, (tile, kind, target) in enumerate(trace):
        print(f"TRACE {who} tick={tick} tile={tile} goal={getattr(kind, 'value', kind)} target={target}")  # shown with -s
    return trace


def _assert_no_walk_to_the_centre(scene: Scene, trace: list[Any]) -> None:
    assert all(kind != ProjectKind.STABILIZE for _, kind, _ in trace), f"held a stabilize project: {trace}"
    assert all(target != scene.centre for _, _, target in trace), f"walked for the centre {scene.centre}: {trace}"


def test_a_townsperson_in_a_hazard_takes_its_harvest_and_not_the_region_centre():
    scene = _townsperson()
    trace = _watch(scene, scene.state)

    assert any(kind == GoalKind.HARVESTING for _, kind, _ in trace), f"never took the harvest: {trace}"
    _assert_no_walk_to_the_centre(scene, trace)


def test_a_goblin_at_the_edge_of_its_hazardous_camp_does_not_walk_to_the_centre():
    scene = _goblin()
    trace = _watch(scene, scene.state)

    assert len(trace) == TICKS
    _assert_no_walk_to_the_centre(scene, trace)


def test_the_same_goblin_takes_a_need_goal_once_its_hunger_is_pressing():
    scene = _goblin(hunger=90.0)
    trace = _watch(scene, scene.state)

    assert any(kind == GoalKind.HUNGER for _, kind, _ in trace), f"stayed without its need goal: {trace}"
    _assert_no_walk_to_the_centre(scene, trace)


@pytest.mark.usefixtures("remove_restored_run_dirs")
def test_an_old_save_with_a_stabilize_project_loads_and_its_body_chooses_another_goal(tmp_path):
    from src.core.strategic import (
        ProjectEnd,  # GOAL_RETIRED is read here only, so the two cases above also run on the tree before the change
    )
    from src.engine.scenario_checkpoint import ScenarioCheckpointer
    from src.scenarios.schema import SimulationScenarioDefinition

    scene = _townsperson()
    objective = ObjectiveState(id="obj_old", kind=ObjectiveKind.INVESTIGATE, target="mountain_pass_zone", target_position=scene.centre, status=ObjectiveStatus.ACTIVE)
    old = ProjectState(id="project_stabilize_old", kind=ProjectKind.STABILIZE, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id=objective.id, score=2.9)
    body = scene.state.entities[scene.body_id]
    body = replace(body, strategic=replace(body.strategic, projects={old.id: old}, current_project_id=old.id, current_objective_id=objective.id),
                   navigation=replace(body.navigation, target=scene.centre))
    saved = replace(scene.state, entities={scene.body_id: body})

    spec = SimulationScenarioDefinition(id="old_save", world_composition="highland_traverse", perspective="hero_guild_perspective")
    path = tmp_path / "old.bin"
    ScenarioCheckpointer.save(SimpleNamespace(_kernel=SimpleNamespace(state=saved), _spec=spec, tick=saved.tick), path)  # save reads these three
    restored = ScenarioCheckpointer.restore(path, spec)
    loaded = restored._kernel.state
    restored._kernel.shutdown()
    assert loaded.entities[scene.body_id].strategic.current_project_id == old.id, "setup: the old record is loaded and current"

    run = run_scenario(loaded, ticks=20, observe=lambda s: s.entities[scene.body_id].strategic,
                       trace=lambda s: s.entities[scene.body_id].strategic.current_project_id)

    record = run.observed.projects[old.id]
    assert (record.status, record.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.GOAL_RETIRED)
    assert any(current not in (None, "", old.id) for current in run.trace), f"never held another goal: {run.trace}"
