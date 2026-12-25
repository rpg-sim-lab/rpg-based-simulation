"""The food observer (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES): it answers from the lookups the router and the scorers use, and never changes what it reads."""
from __future__ import annotations

import copy
from dataclasses import replace
from typing import Iterator

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.intent_result import IntentResult
from src.core.state import InventoryComponent
from src.ai.goals import food_observation as observed
from src.ai.goals.kind_group import is_person
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import EntityRole, Faction
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, CorpseState, EntityState, GroundItemState, ResourceNodeState
from src.core.updates import NavigationUpdate, StateUpdate, EntityUpdate
from src.engine import behavior_consumers
from src.engine.body_verdicts import PERSON_TRAIT
from src.engine.carcass import RAW_MEAT_ITEM
from src.engine.pipeline_phases.interactions import InteractionPhase
from src.content_semantics.faction import get_faction_semantics_service

TILE = (10.0, 10.0)


@pytest.fixture(scope="module", autouse=True)
def _consumers() -> Iterator[None]:
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str, faction_id: str, pos=TILE) -> EntityState:
    return (V2EntityBuilder(eid).kind(species).location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": species, "faction_id": faction_id})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).biological(hunger=90.0).build())


def _dead(body: EntityState) -> EntityState:
    return replace(body, combat=replace(body.combat, alive=False, hp=0), lifecycle=replace(body.lifecycle, death_record=DeathRecord(cause=DeathCause.COMBAT, tick=9)))


def _corpse(cid: int, dead_eid: int, items) -> CorpseState:
    return CorpseState(id=cid, original_entity_id=dead_eid, position=TILE, items=list(items), decay_tick=500)


def _state(bodies, corpses=(), nodes=(), ground=()) -> AuthoritativeState:
    return AuthoritativeState(tick=10, seed=1, entities={e.id: e for e in bodies}, corpses={c.id: c for c in corpses},
                              resource_nodes={n.id: n for n in nodes}, ground_items={g.id: g for g in ground})


def _heading_to_the_tile(eid: int) -> StateUpdate:
    return StateUpdate(entity_updates={eid: EntityUpdate(entity_id=eid, navigation=NavigationUpdate(target_set=TILE))})


MEAT = [ItemStack(RAW_MEAT_ITEM, 3)]


def _fixture(name: str) -> tuple[AuthoritativeState, EntityState]:
    looter, person, wolf = _body(1, "human", "town_council"), _dead(_body(7, "human", "town_council")), _dead(_body(8, "wolf", "wolf_pack"))
    node = ResourceNodeState(id=5, kind="berry_bush", position=TILE, yields_item="wood", remaining_charges=3, max_charges=3, required_ticks=2)
    ground = GroundItemState(id=6, item_id="wood", quantity=1, position=TILE)
    refused, taken = _corpse(1000001, 7, MEAT), _corpse(1000002, 8, MEAT)
    states = {
        "node wins": _state([looter, person], [refused], nodes=[node]),
        "ground item wins": _state([looter, person], [refused], ground=[ground]),
        "mapped corpse refused whole": _state([looter, person], [refused]),
        "another corpse is taken": _state([looter, person, wolf], [taken, refused]),  # the corpse map keeps the last corpse inserted per tile, so the refused one is mapped
        "mapped corpse refused in part": _state([looter, person], [_corpse(1000001, 7, MEAT + [ItemStack("iron_ore", 1)])]),
    }
    return states[name], looter


@pytest.mark.parametrize("name,router_takes,reports", [
    ("node wins", "node", None),
    ("ground item wins", "ground", None),
    ("mapped corpse refused whole", None, (1000001, 3)),
    ("another corpse is taken", 1000002, (1000001, 3)),
    ("mapped corpse refused in part", 1000001, (1000001, 3)),
])
def test_the_loot_refusal_agrees_with_the_router_on_what_it_would_loot(name, router_takes, reports):
    state, looter = _fixture(name)
    expected = {"node": 5, "ground": 6}.get(router_takes, router_takes)
    assert InteractionPhase._target_at(state, looter, TILE) == expected
    found = observed.loot_refusal(looter, _heading_to_the_tile(looter.id), state)
    assert (None if found is None else (found[0].id, found[1])) == reports


def test_a_body_with_no_target_has_no_loot_refusal():
    state, looter = _fixture("mapped corpse refused whole")
    assert observed.loot_refusal(looter, StateUpdate(), state) is None


@pytest.mark.parametrize("name, first_gets, second_gets, meat_left", [
    ("the first takes all", 3, 0, 0),
    ("they share", 2, 1, 0),
    ("an eater had one unit and the rest is split", 1, 1, 0),
    ("one takes a part and some stays", 1, 0, 2),
])
def test_the_food_in_the_loot_rows_of_one_corpse_adds_up_to_no_more_than_left_it(name, first_gets, second_gets, meat_left):
    state, looter = _fixture("another corpse is taken")
    ids = (looter.id + 1, looter.id + 2)
    prior = replace(state, entities={i: replace(looter, id=i, inventory=InventoryComponent()) for i in ids})
    bags = {ids[0]: [ItemStack(RAW_MEAT_ITEM, first_gets)], ids[1]: [ItemStack(RAW_MEAT_ITEM, second_gets)]}
    corpse = prior.corpses[1000002]
    after = {corpse.id: replace(corpse, items=[ItemStack(RAW_MEAT_ITEM, meat_left)])} if meat_left else {}
    took = IntentResult(None, True, None, "CORPSE", corpse.id)
    update = StateUpdate(entity_updates={i: EntityUpdate(entity_id=i, intent_results=[took]) for i in ids})

    rows = observed.loot_food(prior, update, bags, after)

    credited = [sum(part["quantity"] for part in rows[(i, corpse.id)]) for i in ids]
    assert credited == [first_gets, second_gets], name

def test_every_catalogue_species_is_a_person_exactly_when_its_taboo_fact_says_so():
    repo = get_faction_semantics_service().repo
    assert repo.species
    for species_id, species in sorted(repo.species.items()):
        body = _body(1, species_id, "town_council")
        assert is_person(body) == (PERSON_TRAIT in species.natural_traits), species_id


def test_the_observer_changes_neither_the_body_nor_the_state_it_reads():
    state, looter = _fixture("another corpse is taken")
    state = replace(state, entities={**state.entities, 1: replace(looter, task=replace(looter.task, payload={"action": "EAT", "corpse_id": 1000001}))})
    looter = state.entities[1]
    before_state, before_body = copy.deepcopy(state), copy.deepcopy(looter)
    corpse = state.corpses[1000001]
    observed.known_food(looter, state)
    observed.refused_carcasses(looter, state)
    observed.carried_food(looter)
    observed.open_ways(looter, state)
    observed.true_food(looter, state)
    observed.hunger_corpse_target(looter, state)
    observed.corpse_meal_refusal(looter, corpse, state)
    observed.loot_refusal(looter, _heading_to_the_tile(1), state)
    assert state == before_state and looter == before_body
    assert state.entities == before_state.entities and state.corpses == before_state.corpses
