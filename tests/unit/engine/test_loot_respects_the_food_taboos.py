"""The food taboo where a body takes an item (TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE, plan amendment 2; owner #1093 7859255892 pt2).

A looted stack records no origin, so raw meat of a forbidden body is refused at the corpse: the rest is taken, the meat stays on the body with its decay clock.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Iterator, List, Optional

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.repository import CatalogRepository
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace
from src.core.enums import EntityRole, Faction, ReasonCode
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, CorpseState, EntityState
from src.core.updates import StateUpdate
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine import behavior_consumers, known_places
from src.engine.apply import ApplyPath
from src.engine.carcass import RAW_MEAT_ITEM, lootable_corpse
from src.core.action_record import ActionTarget, TargetSort
from src.engine.meals import meal_offer
from src.engine.economy import ResourceTransactionSystem
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.tactical_rest import food_at_hand
from src.engine.tile_offer import first_takeable
from src.engine.world_dynamics import WorldDynamicsSystem
from src.systems.world_systems.generator import EntityGenerator

TILE = (10.0, 10.0)
CORPSE_ID = 1000002


@pytest.fixture(scope="module", autouse=True)
def _consumers() -> Iterator[None]:
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str, faction_id: str) -> EntityState:
    return (V2EntityBuilder(eid).kind(species).location(*TILE)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": species, "faction_id": faction_id})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())


def _dead(eid: int, species: str, faction_id: str) -> EntityState:
    body = _body(eid, species, faction_id)
    return replace(body, combat=replace(body.combat, alive=False, hp=0))


def _corpse(dead: EntityState, items: Optional[List[ItemStack]] = None, gold: int = 0, corpse_id: int = CORPSE_ID) -> CorpseState:
    stacks = [ItemStack(RAW_MEAT_ITEM, 3)] if items is None else items
    return CorpseState(id=corpse_id, original_entity_id=dead.id, position=TILE, items=stacks, decay_tick=500, gold=gold)


def _state(taker: EntityState, dead: List[EntityState], corpses: List[CorpseState], tick: int = 5) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in [taker, *dead]}, corpses={c.id: c for c in corpses})


def _loot(state: AuthoritativeState, update: Optional[StateUpdate] = None) -> StateUpdate:
    """The last tick of body 1's loot action on the corpse, then the transfer phase."""
    record = ActionRecord("loot", ActionTarget(TargetSort.CORPSE, CORPSE_ID), since_tick=0, until_tick=state.tick)
    looting = replace(state, entities={**state.entities, 1: replace(state.entities[1], action=record)})
    return ResourceTransactionSystem.resolve_all(state, BodyActionPhase.run(looting, update or StateUpdate()))


def _requesting(state: AuthoritativeState) -> Optional[ActionRecord]:
    """The record the action step starts when body 1 asks for the corpse."""
    body = state.entities[1]
    body = replace(body, task=replace(body.task, work_kind="ENTITY_ACT", payload={"action": "INTERACT", "target_id": CORPSE_ID}))
    staged = BodyActionPhase.run(replace(state, entities={**state.entities, 1: body}), StateUpdate()).entity_updates.get(1)
    return None if staged is None or staged.action is None else staged.action.set_record


def _after(state: AuthoritativeState, resolved: StateUpdate) -> AuthoritativeState:
    return ApplyPath.apply_generation(state, resolved, next_tick=state.tick + 1)


def _held(entity: EntityState) -> dict:
    return {s.item_id: s.quantity for s in entity.inventory.items if s.quantity > 0}


def test_a_declaring_looter_leaves_a_persons_meat_and_takes_the_rest() -> None:
    """The other stacks and the coin are taken; the meat stays on the body with its decay tick."""
    dead = _dead(2, "orc", "orc_clan")
    corpse = _corpse(dead, [ItemStack(RAW_MEAT_ITEM, 3), ItemStack("iron_ore", 1)], gold=7)
    state = _state(_body(1, "human", "town_council"), [dead], [corpse])

    after = _after(state, _loot(state))

    held = _held(after.entities[1])
    assert held.get("iron_ore") == 1 and RAW_MEAT_ITEM not in held
    assert after.entities[1].inventory.gold == state.entities[1].inventory.gold + 7
    kept = after.corpses[CORPSE_ID]
    assert [(s.item_id, s.quantity) for s in kept.items] == [(RAW_MEAT_ITEM, 3)]
    assert kept.gold == 0 and kept.decay_tick == corpse.decay_tick


def test_a_corpse_with_only_refused_meat_and_no_coin_gives_no_transfer() -> None:
    """Nothing to take: the action stops and the body is unchanged."""
    dead = _dead(2, "orc", "orc_clan")
    state = _state(_body(1, "human", "town_council"), [dead], [_corpse(dead)])

    resolved = _loot(state)

    assert not resolved.entity_updates[1].resource_transfers and resolved.entity_updates[1].action.clear
    after = _after(state, resolved)
    assert after.corpses[CORPSE_ID] == state.corpses[CORPSE_ID] and RAW_MEAT_ITEM not in _held(after.entities[1])


@pytest.mark.parametrize("taker_faction, dead_species, dead_faction", [("neutral", "orc", "orc_clan"), ("town_council", "wolf", "wild_beast_pack")])
def test_a_body_that_refuses_nothing_there_takes_the_whole_corpse(taker_faction: str, dead_species: str, dead_faction: str) -> None:
    """A non-declaring looter, or a corpse of another faction's beast, is looted whole as before."""
    dead = _dead(2, dead_species, dead_faction)
    state = _state(_body(1, "human", taker_faction), [dead], [_corpse(dead)])

    after = _after(state, _loot(state))

    assert _held(after.entities[1]).get(RAW_MEAT_ITEM) == 3 and CORPSE_ID not in after.corpses


def test_an_own_faction_non_people_corpse_keeps_its_meat() -> None:
    """The own_faction taboo holds at the loot too."""
    dead = _dead(2, "wolf", "town_council")
    state = _state(_body(1, "human", "town_council"), [dead], [_corpse(dead)])

    after = _after(state, _loot(state))

    assert RAW_MEAT_ITEM not in _held(after.entities[1]) and CORPSE_ID in after.corpses


def test_nothing_is_offered_or_started_on_a_corpse_the_body_would_refuse() -> None:
    """No stuck loop: the corpse is never offered, a request starts nothing, and the food goal does not offer the carcass."""
    dead = _dead(2, "orc", "orc_clan")
    state = _state(_body(1, "human", "town_council"), [dead], [_corpse(dead)])

    assert first_takeable(state, state.entities[1], TILE) is None
    assert _requesting(state) is None

    place = KnownPlace(f"carcass:{CORPSE_ID}", "carcass:orc", TILE, 5, replace(known_places.carcass_sign(known_places.perception_settings(), state.corpses[CORPSE_ID], state.entities[1]), food_visible=True))
    assert known_places._usable_carcass(state.entities[1], place) is False


def test_a_body_that_may_loot_is_offered_the_corpse_and_starts() -> None:
    """The control for the refusal test."""
    dead = _dead(2, "orc", "orc_clan")
    state = _state(_body(1, "human", "neutral"), [dead], [_corpse(dead)])

    assert first_takeable(state, state.entities[1], TILE) == CORPSE_ID
    assert _requesting(state).target.number == CORPSE_ID


def test_a_refused_corpse_does_not_hide_another_on_the_same_tile() -> None:
    """The other corpse on the tile is picked."""
    person, beast = _dead(2, "orc", "orc_clan"), _dead(3, "wolf", "wild_beast_pack")
    lootable, refused = _corpse(beast, corpse_id=1000003), _corpse(person)
    state = _state(_body(1, "human", "town_council"), [person, beast], [lootable, refused])

    assert lootable_corpse(state.entities[1], state, refused) == lootable


def _decay(state: AuthoritativeState, tick: int) -> tuple:
    at = replace(state, tick=tick)
    return at, WorldDynamicsSystem.resolve_dynamics(at, StateUpdate(), EntityGenerator(42))


def _decayed_quantities(update: StateUpdate) -> List[float]:
    return [e.payload["quantity"] for e in update.world_events_add if e.category == WorldEventCategory.MEAT_DECAYED]


def test_a_kept_meat_corpse_decays_on_its_own_clock_and_records_the_kept_meat() -> None:
    """One MEAT_DECAYED record with the kept quantity, then the body is gone."""
    dead = _dead(2, "orc", "orc_clan")
    state = _state(_body(1, "human", "town_council"), [dead], [_corpse(dead, gold=4)])
    looted = _after(state, _loot(state))

    at, update = _decay(looted, looted.corpses[CORPSE_ID].decay_tick)

    assert _decayed_quantities(update) == [3.0]
    assert CORPSE_ID not in _after(at, ResourceTransactionSystem.resolve_all(at, update)).corpses


def test_a_partial_loot_on_the_decay_tick_records_the_meat_left_and_the_body_leaves_on_that_tick() -> None:
    """The looter takes the coin and refuses the meat; the body leaves this tick and its one record holds the meat."""
    dead = _dead(2, "orc", "orc_clan")
    state = _state(_body(1, "human", "town_council"), [dead], [_corpse(dead, gold=4)])
    at, decaying = _decay(state, state.corpses[CORPSE_ID].decay_tick)

    resolved = _loot(at, decaying)

    assert _decayed_quantities(resolved) == [3.0]
    assert CORPSE_ID not in _after(at, resolved).corpses

def _hungry_at_a_person(faction_id: str) -> tuple:
    """A starving human of ``faction_id`` on the carcass of a goblin of another faction, so only the people taboo can refuse it."""
    eater = _body(1, "human", faction_id)
    eater = replace(eater, biological=replace(eater.biological, hunger=100.0))
    dead = _dead(2, "goblin", "goblin_warband")
    return eater, _state(eater, [dead], [_corpse(dead)])


@pytest.mark.parametrize("faction_id, eats", [("town_council", False), ("neutral", True)])
def test_eating_in_place_skips_a_persons_carcass_only_for_a_declaring_culture(faction_id: str, eats: bool) -> None:
    """A starving body on the carcass: a declaring culture is offered no meal, a non-declaring one is."""
    eater, state = _hungry_at_a_person(faction_id)
    update = food_at_hand(state, eater)
    assert (update is not None) is eats


@pytest.mark.parametrize("faction_id, eats", [("town_council", False), ("neutral", True)])
def test_an_eat_action_aimed_at_a_persons_carcass_is_refused_where_the_meal_is_taken(faction_id: str, eats: bool) -> None:
    """No selection step ran: the action names the corpse itself."""
    eater, state = _hungry_at_a_person(faction_id)
    offer = meal_offer(state, eater, ActionTarget(TargetSort.CORPSE, CORPSE_ID))
    assert (offer.transfer is not None) is eats
    if not eats:
        assert offer.reason == ReasonCode.SOURCE_DEPLETED
