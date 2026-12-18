"""Appraisal of one entity by another: the read-only questions behind hunting, wariness and threat (decisions 44-49).

A kind declares properties (diet, edibility, size, power, wits) and nothing else. Whether one entity can eat, can overcome or is
threatened by another is derived here, from those properties, the observer's own KNOW-04 prior and what is perceived. No function reads a
role, a trait list or a predator/prey label, and none mutates state. Constants live in one table with their fiction reason.
"""
from __future__ import annotations

import logging
from enum import Enum
from typing import TYPE_CHECKING, Optional

from src.cognition.common_knowledge import believed_danger_rank
from src.content.schema import PROPERTY_BANDS
from src.core.items import food_class
from src.core.species import species_of
from src.engine.behavior_consumers import (
    get_entity_signals,
    get_kind_properties,
    get_perception_gate,
)
from src.engine.tactical_threat import coming_for
from src.engine.tile_distance import chebyshev_tile_distance, manhattan_tile_distance

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from src.core.state import EntityState

# Fiction reasons for the constants (one table, never scattered).
THREAT_RANGE = 4  # tiles: close enough that a creature that can eat you and is coming for you has to be acted on now
WARY_DISTANCE = 5  # tiles: farther than THREAT_RANGE, so a wary creature starts keeping its distance before it is in danger
# A subject believes it can overcome a kind only when its own power band ranks STRICTLY above the danger it believes that kind poses; a tie
# is "cannot": wild creatures avoid a fight with an equal.
HUNT_HUNGER = 40.0  # hunger at which a subject will hunt: the line at which food on hand would be eaten (tactical_rest.EAT_CARRIED_MIN_HUNGER)


class Relation(str, Enum):
    """How one entity regards another, strongest first."""

    FACTION_HOSTILE = "FACTION_HOSTILE"  # the faction semantics rate it hostile (people and monster factions)
    PREDATION = "PREDATION"  # I am hungry, my diet can eat its body and I believe I can overcome it
    THREATENING = "THREATENING"  # it can eat me, is within THREAT_RANGE and is coming for me
    WARY = "WARY"  # it can eat me and I believe I cannot overcome it (what it IS; hunger is never read)
    NONE = "NONE"


def perceives(entity: "EntityState", other: "EntityState", *, night: bool, tick: Optional[int], include_dead: bool = False) -> bool:
    """True when ``entity`` perceives the living ``other`` through the perception gate. ``night`` (the caller's ``is_night(state.world_time)``) lowers vision two levels
    for a kind whose senses do not declare night vision (PERC-02). A gate error is NOT perception: it is logged at ERROR and the other is not perceived.
    ``include_dead`` (default False) skips only the alive requirement, for the sites that read a body lying in reach (grief, danger salience): the gate is the same."""
    if not include_dead and not other.combat.alive:
        return False
    if entity.navigation.lodged_in is not None or other.navigation.lodged_in is not None:
        return False  # F3 (divergence 2.155): a lodger sees no one outside and is seen by no one outside
    dist = manhattan_tile_distance(entity.navigation.position, other.navigation.position)
    reach = chebyshev_tile_distance(entity.navigation.position, other.navigation.position)
    try:
        return bool(get_perception_gate().can_perceive(entity, get_entity_signals(other, tick), {"distance": float(dist), "reach": float(reach), "night": night}).perceived)
    except Exception:  # noqa: BLE001 - a gate error is not perception (PERC-02); it must be seen in the log, never swallowed
        logger.error("perception gate error: entity %s toward %s", entity.id, other.id, exc_info=True)
        return False


def refuses_own_kind(eater_kind: Optional[str], body_kind: Optional[str]) -> bool:
    """True when ``body_kind`` is the eater's own species and that species is not declared ``eats_own_kind`` (item 6 stage R2: the one own-kind rule; the diet is a separate test)."""
    if eater_kind is None or eater_kind != body_kind:
        return False
    species, _ = get_kind_properties(eater_kind)
    return species is None or not species.eats_own_kind


def can_eat_kind(eater_kind: Optional[str], body_kind: Optional[str]) -> bool:
    """True when a body of species ``body_kind`` feeds a food class the ``eater_kind`` body can eat (both read from content), and, when the two are one species, the species is declared ``eats_own_kind`` (item 6 stage R2: the one place the own-kind rule lives)."""
    _, eater_body = get_kind_properties(eater_kind)
    _, other_body = get_kind_properties(body_kind)
    if eater_body is None or other_body is None or refuses_own_kind(eater_kind, body_kind):
        return False
    return bool(set(eater_body.diet or ()) & set(other_body.edible_as or ()))


def can_eat(eater: "EntityState", other: "EntityState") -> bool:
    """True when the living ``other``'s body feeds a food class the eater's body can eat (both read from content; see ``can_eat_kind`` for the own-kind rule)."""
    return other.combat.alive and can_eat_kind(species_of(eater), species_of(other))


def can_eat_item(eater: "EntityState", item_id: str) -> bool:
    """True when ``item_id`` is food whose class the eater's body can eat (decision 44: the diet gate).

    A body whose diet is undeclared, or an entity with no known species, keeps the legacy "eats any food" behaviour: missing data gates
    nothing. This fallback is for hand-built (non-compiled) entities only: a compiled world resolves every living body to a declared diet or
    does not compile (``worldbuilding/diet_declaration.py``, TCK-20261014-EVERY-COMPILED-LIVING-BODY-RESOLVES-TO-A-DECLARED-DIET-OR-THE-WORLD-DOES-NOT-COMPILE)."""
    return kind_can_eat_item(species_of(eater), item_id)


def kind_can_eat_item(species_id: Optional[str], item_id: str) -> bool:
    """``can_eat_item`` for a kind (a species id) rather than an entity: what a camp's creatures, not one individual, can eat."""
    item_class = food_class(item_id)
    if item_class is None:
        return False
    _, body = get_kind_properties(species_id)
    if body is None or body.diet is None:
        return True
    return item_class in body.diet


def can_use_inn_meal(eater: "EntityState") -> bool:
    """True when the inn's free meal (a prepared meal) is in the eater's diet; an undeclared diet keeps the legacy behaviour (hand-built entities only:
    a compiled world declares every body's diet, see ``kind_can_eat_item``)."""
    _, body = get_kind_properties(species_of(eater))
    return body is None or body.diet is None or "prepared" in body.diet


def can_overcome(entity: "EntityState", other: "EntityState") -> bool:
    """True when ``entity``'s own power band ranks strictly above the danger it believes ``other``'s kind poses (its KNOW-04 prior).

    M0 shortcut, closed by Milestone 1's one-appraisal child: the belief is about the kind, never this individual, so it cannot see the
    target's visible condition, the subject's own condition or a group. A coarse-band tie resolves to "cannot overcome"."""
    species, _ = get_kind_properties(species_of(entity))
    if species is None or species.power is None:
        return False
    return PROPERTY_BANDS.index(species.power) > believed_danger_rank(entity, other)


def _distance(entity: "EntityState", other: "EntityState") -> float:
    return float(manhattan_tile_distance(entity.navigation.position, other.navigation.position))


def appraise(entity: "EntityState", other: "EntityState", *, night: bool, tick: Optional[int]) -> Relation:
    """The non-faction relation of ``entity`` toward the perceived ``other``: PREDATION, THREATENING, WARY or NONE."""
    if entity.id == other.id or not perceives(entity, other, night=night, tick=tick):
        return Relation.NONE
    # Cheapest gate first; the KNOW-04 capability estimate runs only when every cheaper gate has passed.
    if can_eat(entity, other) and entity.biological.hunger >= HUNT_HUNGER and can_overcome(entity, other):
        return Relation.PREDATION
    if can_eat(other, entity):
        if _distance(entity, other) <= THREAT_RANGE and coming_for(other, entity, tick):
            return Relation.THREATENING
        if not can_overcome(entity, other):
            return Relation.WARY
    return Relation.NONE
