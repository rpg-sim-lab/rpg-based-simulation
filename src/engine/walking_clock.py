"""The walking clock: the body's kind, the ground, its load and its wounds give one number, the ticks it takes for a tile.

The kind's ticks are ``walk_ticks`` of its species row, the load numbers ``data/content/movement/walking_settings.yaml``, the wounds the pace of the held body states. A gait adds one factor
on the time and a price in stamina (``gait_terms``). Movement carries the result on ``navigation.step_ready_tick``, so the unused part of a tick is kept. Nothing is stored here."""
from __future__ import annotations

from typing import NamedTuple, Optional, Tuple

from src.content.body_states import is_out_of_breath
from src.content.common_knowledge_seed import warmed_catalog
from src.content.walking_settings import WalkingSettings, walking_settings
from src.core.inventory import InventoryService
from src.core.items import ItemRegistry
from src.core.movement_modes import Gait
from src.core.species import species_of
from src.core.state import EntityState
from src.engine.body_states import held_pace
from src.progression.class_tiers import attributes_in_effect

# A body whose kind no species row describes (a test body; no body of a compiled world) walks one tick a tile and counts as a medium body.
NO_KIND_WALK_TICKS = 1.0
NO_KIND_SIZE = "medium"


class GaitTerms(NamedTuple):
    """What a gait does to one tile: the factor on the walking ticks and the stamina it costs."""
    time_factor: float
    price: float


class Legs(NamedTuple):
    """What a body's species row says about its movement."""
    walk_ticks: float
    size: str
    run_factor: Optional[float]


def gait_terms(entity: EntityState, gait: Gait) -> GaitTerms:
    """A gait's time and price for this body, together: the step, the swap of places and every later gait read them here."""
    settings = walking_settings()
    if gait is Gait.WALK:
        return GaitTerms(1.0, settings.walk_price)
    own = _kind(entity).run_factor
    return GaitTerms(settings.run_factor if own is None else own, settings.run_price)


def step_ticks(entity: EntityState, tile_cost: float, gait: Gait = Gait.WALK) -> float:
    """The ticks a step onto a tile of ``tile_cost`` takes this body: ``tile_cost`` times its kind's ticks and the gait's factor, never under one tick, then times its load and its held states.
    A walked tile with neither load nor state is ``tile_cost`` times the kind's ticks as it is, so the part of a tick a road saves counts, up to the one step a tick movement allows."""
    base = tile_cost * _kind(entity).walk_ticks
    if gait is Gait.RUN:
        base = max(base * gait_terms(entity, gait).time_factor, 1.0)
    return _paced(base, load_factor(entity), held_pace(entity))


def running_gain(entity: EntityState, tile_cost: float) -> float:
    """The share of a tile's time this body saves by running it: 0 where walking already takes the least a step can take (a road, a kind that walks a tile a tick) and for a kind whose run factor is 1."""
    walking = max(step_ticks(entity, tile_cost), 1.0)
    return 1.0 - max(step_ticks(entity, tile_cost, Gait.RUN), 1.0) / walking


def may_run(entity: EntityState) -> bool:
    """A body that is not out of breath and has the stamina for one more running tile."""
    return not is_out_of_breath(entity) and entity.stamina.current >= gait_terms(entity, Gait.RUN).price


def choose_gait(haste: float, gain: float, breath: float, breath_weight: float, able: bool) -> Gait:
    """Run when what the move is worth times the time saved outweighs the breath spent. ``breath`` is the share of stamina left AFTER a running tile; numbers only, nothing is read."""
    return Gait.RUN if able and haste * gain > breath_weight * (1.0 - breath) else Gait.WALK


def step_gait(entity: EntityState, tile_cost: float, haste: float) -> Gait:
    """The gait of the step onto a tile of ``tile_cost``, weighed at that tile for a walk worth ``haste``."""
    if haste <= 0.0:
        return Gait.WALK
    breath = (entity.stamina.current - gait_terms(entity, Gait.RUN).price) / max(1.0, entity.stamina.max_stamina)
    return choose_gait(haste, running_gain(entity, tile_cost), breath, walking_settings().breath_weight, may_run(entity))


def seen_pace(other: EntityState) -> float:
    """What another body may know about ``other``'s legs: its kind's ticks for a plain tile. It never asks the load or the held states."""
    return _paced(_kind(other).walk_ticks, 1.0, None)


def _paced(base: float, load: float, wounds: Optional[float]) -> float:
    """``base`` ticks, never under one tick once a load or a held state slows the body, then times both."""
    if load == 1.0 and wounds is None:
        return base
    return max(base, 1.0) * load * (1.0 if wounds is None else wounds)


def own_pace(entity: EntityState) -> float:
    """What a body knows about its own legs: the ticks a plain tile takes it now."""
    return step_ticks(entity, 1.0)


def travel_ticks(body: EntityState, place: Tuple[float, float]) -> float:
    """The ticks the body's own legs take for the straight way to ``place``: the tiles (Manhattan) times ``own_pace``; the estimate leaves out the ground."""
    px, py = body.navigation.position
    return (abs(px - place[0]) + abs(py - place[1])) * own_pace(body)


def step_start(entity: EntityState, tick: int) -> float:
    """The clock value a step of this body begins at on ``tick``: the carried one while it lies within the last tick, else the tick itself."""
    ready = entity.navigation.step_ready_tick
    return ready if ready > tick - 1 else float(tick)


def claim_order_key(entity: EntityState, tick: int) -> Tuple[float, int]:
    """Who gets a tile two bodies want, smaller first: the one that started towards it first (its step's start, earlier by the ticks it has waited since its last step ahead, at most the setting; a step back or a push aside leaves the count),
    then the lower id."""
    waited = min(entity.navigation.wait_count, walking_settings().claim_wait_credit_max)
    return step_start(entity, tick) - waited, entity.id


def load_factor(entity: EntityState) -> float:
    """How many times as long what the body carries makes a step: 1.0 up to the free share of its capacity, then evenly up to the full factor."""
    weight = carried_weight(entity)
    if weight <= 0.0:
        return 1.0
    settings = walking_settings()
    share = weight / carry_capacity(entity, settings)
    if share <= settings.load_free_share:
        return 1.0
    part = min(1.0, (share - settings.load_free_share) / (settings.load_full_share - settings.load_free_share))
    return 1.0 + (settings.load_full_factor - 1.0) * part


def carried_weight(entity: EntityState) -> float:
    """The weight of the bag, plus every worn or held item that is not in the bag (an item that is in it is counted there, once)."""
    total = InventoryService.calculate_total_weight(entity.inventory)
    in_bag = {stack.item_id for stack in entity.inventory.items}
    for item_id in entity.equipment.slots.values():
        if item_id and item_id not in in_bag:
            definition = ItemRegistry.get(item_id)
            if definition is not None:
                total += definition.weight
    return total


def carry_capacity(entity: EntityState, settings: Optional[WalkingSettings] = None) -> float:
    """What the body can carry: grown by its effective strength above the floor, times the factor of its kind's body size."""
    numbers = walking_settings() if settings is None else settings
    identity = entity.identity
    strength = attributes_in_effect(entity.attributes, identity.active_breakthroughs, identity.class_id).strength
    capacity = numbers.capacity_base + numbers.capacity_per_strength * max(0, strength - numbers.capacity_strength_floor)
    return capacity * numbers.size_factor[_kind(entity).size]


def _kind(entity: EntityState) -> Legs:
    """The kind's ticks for a plain tile, its body size and its own run factor from the species row; a body model that declares no size counts as medium."""
    catalog = warmed_catalog()
    species_id = species_of(entity)
    species = catalog.get_species(species_id) if species_id else None
    if species is None:
        return Legs(NO_KIND_WALK_TICKS, NO_KIND_SIZE, None)
    body = catalog.get_body_model(species.body_model)
    size = body.size if body is not None else None
    return Legs(species.walk_ticks, size or NO_KIND_SIZE, species.run_factor)
