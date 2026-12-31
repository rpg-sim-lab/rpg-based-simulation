"""Who may take what from a resource node (TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED, divergence 2.305):
food follows the diet, anything else needs the species trait ``tool_user``, an unknown species is not gated. Real catalog species."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.ai.goals.scorers import HarvestScorer
from src.ai.goals.told_area import material_destination
from src.content.perception_settings import perception_settings
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState, ResourceNodeState
from src.core.strategic import (
    BlockerState,
    LeadCertainty,
    LeadState,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
)
from src.core.updates import EntityUpdate, InteractionUpdate, StateUpdate, TaskUpdate
from src.engine import behavior_consumers
from src.engine.appraisal import can_eat_item, can_gather_item
from src.engine.domain.core_actions import CoreActions
from src.engine.interaction import CANNOT_GATHER_REJECTION_KEY, InteractionSystem
from src.engine.known_places import node_sign, with_known_places
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_objective import pursue_objective
from src.systems.strategic_systems.detour import DetourSuggestionSystem
from src.world.providers.resources import ResourceOpportunityProvider
from tests.helpers.clock import DAY_WORLD_TIME

_CATALOG = CatalogRepository("data/content")
_CATALOG.load_all()
SPECIES = sorted(_CATALOG.species)
HERE = (10.0, 10.0)
NODE_ID = 10_001
MATERIALS = ("wood", "iron_ore", "herb")


@pytest.fixture(autouse=True)
def _consumers():
    behavior_consumers.configure_behavior_consumers(_CATALOG)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(species, eid=1):
    return V2EntityBuilder(eid).kind(species).location(*HERE).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build()


def _node(item="wood", nid=NODE_ID, pos=HERE, kind="wood_node"):
    return ResourceNodeState(id=nid, kind=kind, position=pos, yields_item=item, remaining_charges=5, max_charges=5, required_ticks=1)


def _state(body, *nodes):
    return AuthoritativeState(world_time=DAY_WORLD_TIME, tick=5, seed=1, entities={body.id: body}, resource_nodes={n.id: n for n in nodes})


def _knowing(body, state):
    settings = perception_settings()
    return with_known_places(body, [KnownPlace(f"node:{n.id}", n.kind, n.position, int(state.tick), node_sign(n, settings)) for n in state.resource_nodes.values()], 8)


@pytest.mark.parametrize("species", SPECIES)
def test_materials_follow_the_trait_and_food_follows_the_diet(species):
    body = _body(species)
    tools = "tool_user" in _CATALOG.species[species].natural_traits
    assert [can_gather_item(body, item) for item in MATERIALS] == [tools] * len(MATERIALS)
    for food in ("wild_berries", "grass_cover", "raw_meat"):
        assert can_gather_item(body, food) == can_eat_item(body, food)


def test_an_unknown_species_is_not_gated():
    assert all(can_gather_item(_body("no_such_kind_in_content"), item) for item in MATERIALS)


@pytest.mark.parametrize("species,gathers", [("wolf", False), ("spider", False), ("small_plant_eater", False), ("human", True)])
def test_the_harvest_goal_is_offered_only_for_what_the_body_may_gather(species, gathers):
    node = _node(pos=(12.0, 10.0))
    state = _state(_body(species), node)
    assert (HarvestScorer().score(_knowing(state.entities[1], state), state).utility > 0.0) is gathers


def test_a_refused_node_is_skipped_for_the_next_one_it_may_gather():
    wood = _node(pos=(11.0, 10.0))
    grass = _node("grass_cover", nid=NODE_ID + 1, pos=(14.0, 10.0), kind="cover_patch_low")
    state = _state(_body("small_plant_eater"), wood, grass)
    assert HarvestScorer().score(_knowing(state.entities[1], state), state).target_id == str(grass.id)


@pytest.mark.parametrize("species,offered", [("wolf", 0), ("human", 1)])
def test_the_resource_provider_offers_no_refused_node(species, offered):
    body = _body(species)
    body = replace(body, navigation=replace(body.navigation, region_id="near_forest"))
    assert len(ResourceOpportunityProvider.get_opportunities(body, _state(body, _node()))) == offered


@pytest.mark.parametrize("species,destination", [("wolf", None), ("human", (48.0, 12.0))])
def test_a_material_blocker_gives_a_non_gatherer_no_destination(species, destination):
    body = _body(species)
    lead = LeadState(id="l", kind="location", subject="iron_ore", detail="48,12", certainty=LeadCertainty.PRECISE)
    blocker = BlockerState(id="b", kind="material", subject="iron_ore", severity=1.0)
    body = replace(body, strategic=replace(body.strategic, leads={"l": lead}, blockers={"b": blocker}))
    assert material_destination(_state(body), body, "iron_ore") == destination


def _on_objective(species, kind):
    objective = ObjectiveState(id=f"harvesting_{NODE_ID}", kind=kind, target=str(NODE_ID), target_position=HERE, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=ProjectKind.HARVESTING, status=ProjectStatus.ACTIVE, score=50.0, objectives=[objective], active_objective_id=objective.id)
    body = _body(species)
    return replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p", current_objective_id=objective.id))


@pytest.mark.parametrize("kind", [ObjectiveKind.REACH_LOCATION, ObjectiveKind.REACH_RESOURCE])
def test_a_non_gatherer_arriving_at_a_node_ends_the_project_way_closed(kind):
    body = _on_objective("wolf", kind)
    update = pursue_objective(_state(body, _node()), body, [], TacticalDecisionSystem._resolve_target_position)
    assert update.task is None and update.interaction is None
    ended = update.strategic.projects_add_or_update[0]
    assert (ended.status, ended.ended_by) == (ProjectStatus.ABANDONED, ProjectEnd.WAY_CLOSED)
    assert update.strategic.current_project_id_set == ""


def test_a_dispatched_interact_fails_and_releases_the_task():
    body = _body("wolf")
    state = _state(body, _node())
    refused = CoreActions.execute_interact(body, {"target_id": NODE_ID}, state)[1]
    assert refused.navigation.failure_reason == ReasonCode.CANNOT_GATHER and refused.interaction is None
    routed = ActionRoutingPhase.route(state, StateUpdate(entity_updates={1: EntityUpdate(
        entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": NODE_ID}))}))
    assert routed.entity_updates[1].task.payload_set == {}


def test_authoritative_apply_transfers_nothing_and_counts_the_rejection():
    body = _body("wolf")
    state = _state(body, _node())
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "INTERACT", "target_id": NODE_ID}))})
    refined = BodyActionPhase.run(state, update)
    assert refined.entity_updates[1].action is None and not refined.entity_updates[1].resource_transfers
    assert not refined.node_updates
    assert refined.rejections_delta[CANNOT_GATHER_REJECTION_KEY] == 1
    assert not InteractionSystem.can_take(state, body, NODE_ID)


@pytest.mark.parametrize("species,detours", [("wolf", []), ("goblin", ["l1"])])
def test_a_detour_to_a_material_lead_is_suggested_only_to_a_body_that_may_gather_it(species, detours):
    body = (V2EntityBuilder(1).kind(species).location(*HERE)
            .strategic(blockers={"b1": BlockerState(id="b1", kind="material", subject="iron_ore", severity=0.8)},
                       leads={"l1": LeadState(id="l1", kind="location", subject="iron_ore", detail="48,12", certainty=LeadCertainty.PRECISE)})
            .build())
    assert [s.lead_id for s in DetourSuggestionSystem.suggest_detours(body, current_tick=100)] == detours
