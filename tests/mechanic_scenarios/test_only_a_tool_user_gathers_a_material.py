"""Bible 03 section 3, "Who May Gather What" (divergence 2.305): beside the same wood node a human gathers and a wolf does not.

Both bodies stand beside the one node of the scene from the start and know it; needs are zero, the land is calm, nothing else is on the map.
The control differs in one rule only: the wolf's species is read with the trait ``tool_user``, and then the wolf gathers too. No visit errand is involved.
In the second scene the wolf already holds a harvest project on that node: the project ends and no other harvest project follows it.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectEnd, ProjectState, ProjectStatus
from src.engine import appraisal, known_places
from src.engine.known_places import node_sign, with_known_places
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import Arm, compile_world, empty_inventories, run_scenario, run_with_control
from tests.helpers.staging import at, at_time, pick_body, place_food, stage, with_needs

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("mechanic_scenario")]

WORLD = "frontier_extended"
NODE_KIND, ITEM = "wood_node", "wood"
CHARGES, WINDOW = 10, 200


def _scene(wolf_id, human_id):
    def only_these(state):
        entities = {}
        for body_id in (wolf_id, human_id):
            body = state.entities[body_id]
            spatial = body.cognition.memory.spatial
            memory = replace(body.cognition.memory, spatial=known_places.forget(spatial, list(spatial.known_places)))
            entities[body_id] = replace(body, cognition=replace(body.cognition, memory=memory))
        calm = {rid: replace(region, hazard_level=0.0) for rid, region in state.regions.items()}
        return replace(state, entities=entities, buildings={}, building_tiles={}, resource_nodes={}, ground_items={}, corpses={}, regions=calm)

    def beside_the_node(state):
        (node,) = state.resource_nodes.values()
        x, y = node.position
        state = stage(at(wolf_id, (x - 1.0, y)), at(human_id, (x + 1.0, y)))(state)
        seen = KnownPlace(f"node:{node.id}", node.kind, node.position, int(state.tick), node_sign(node, perception_settings()))
        entities = {}
        for body_id, body in state.entities.items():
            body = replace(body, navigation=replace(body.navigation, target=None, home_position=body.navigation.position if body.navigation.home_position else None))
            entities[body_id] = with_known_places(body, [seen], 8)
        return replace(state, entities=entities)

    def apply(state):
        near = state.entities[wolf_id].navigation.position
        return stage(only_these, place_food(NODE_KIND, near, CHARGES, world_id=WORLD), beside_the_node, empty_inventories, at_time(DAY_WORLD_TIME),
                     with_needs(wolf_id, hunger=0.0, sleep_debt=0.0), with_needs(human_id, hunger=0.0, sleep_debt=0.0))(state)
    return apply


@contextmanager
def _wolves_use_tools():
    read = appraisal.kind_facts

    def with_the_trait(species_id):
        facts = read(species_id)
        return replace(facts, tool_user=True) if species_id == "wolf" else facts

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(appraisal, "kind_facts", with_the_trait)
        yield


def _wood(state, body_id):
    return sum(s.quantity for s in state.entities[body_id].inventory.items if s.item_id == ITEM)


def test_beside_the_same_wood_node_the_human_gathers_and_the_wolf_does_not():
    world = compile_world(WORLD)
    wolf_id, human_id = pick_body(world, species="wolf"), pick_body(world, species="human")

    def check_setup(state, arm: Arm):
        (node,) = state.resource_nodes.values()
        assert node.yields_item == ITEM and set(state.entities) == {wolf_id, human_id}
        for body_id in (wolf_id, human_id):
            x, y = state.entities[body_id].navigation.position
            assert abs(node.position[0] - x) + abs(node.position[1] - y) == 1
            assert f"node:{node.id}" in state.entities[body_id].cognition.memory.spatial.known_places
        return True

    def watch(state):
        wolf = state.entities[wolf_id]
        project = wolf.strategic.projects.get(wolf.strategic.current_project_id or "")
        kind = None if project is None else str(getattr(project.kind, "value", project.kind)).lower()
        return (kind, wolf.task.payload.get("action"), None if wolf.action is None else wolf.action.target.number, wolf.navigation.position, _wood(state, wolf_id), _wood(state, human_id))

    result = run_with_control(lambda: compile_world(WORLD), ticks=WINDOW, observe=lambda s: None, trace=watch,
                              stage_treatment=_scene(wolf_id, human_id), control_rule_off=_wolves_use_tools, check_setup=check_setup)

    treatment = result.treatment.trace
    assert treatment[-1][5] > 0, f"the human gathered no wood: {treatment[::20]}"
    assert not any(kind == "harvesting" or action == "INTERACT" or target is not None or wood for kind, action, target, _, wood, _ in treatment), treatment[::20]
    assert result.control.trace[-1][4] > 0, f"with the trait the wolf gathers no wood: {result.control.trace[::20]}"


def _holding_harvest(body_id):
    def apply(state):
        (node,) = state.resource_nodes.values()
        body = state.entities[body_id]
        objective = ObjectiveState(id=f"harvesting_{node.id}", kind=ObjectiveKind.REACH_LOCATION, target=str(node.id),
                                   target_position=node.position, status=ObjectiveStatus.ACTIVE)
        project = ProjectState(id="proj_held_harvest", kind=GoalKind.HARVESTING, status=ProjectStatus.ACTIVE, objectives=[objective],
                               active_objective_id=objective.id, score=50.0)
        strategic = replace(body.strategic, projects={project.id: project}, current_project_id=project.id, current_objective_id=objective.id)
        return replace(state, entities={**state.entities, body_id: replace(body, strategic=strategic)})
    return apply


def test_a_wolf_already_holding_a_harvest_project_ends_it_once_and_takes_up_no_other():
    world = compile_world(WORLD)
    wolf_id, human_id = pick_body(world, species="wolf"), pick_body(world, species="human")
    scene = stage(_scene(wolf_id, human_id), _holding_harvest(wolf_id))(world)
    assert scene.entities[wolf_id].strategic.current_project_id == "proj_held_harvest"

    def watch(state):
        wolf = state.entities[wolf_id]
        harvests = tuple((p.id, p.status, p.ended_by) for p in wolf.strategic.projects.values() if p.kind == GoalKind.HARVESTING)
        return harvests, _wood(state, wolf_id)

    trace = run_scenario(scene, ticks=WINDOW, observe=lambda s: None, trace=watch).trace

    assert {project_id for harvests, _ in trace for project_id, _, _ in harvests} <= {"proj_held_harvest"}, trace[::20]
    ends = [(status, ended_by) for harvests, _ in trace for _, status, ended_by in harvests if status != ProjectStatus.ACTIVE]
    assert ends and ends[0] == (ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED), trace[::20]
    assert all(status != ProjectStatus.ACTIVE for harvests, _ in trace[-WINDOW // 2:] for _, status, _ in harvests), trace[::20]
    assert not any(wood for _, wood in trace), trace[::20]
