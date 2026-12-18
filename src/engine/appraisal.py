"""Appraisal of one entity by another: the read-only questions behind hunting, wariness and threat (decisions 44-49).

A kind declares properties (diet, edibility, size, power, wits) and nothing else. Whether one entity can eat, can overcome or is
threatened by another is derived here, from those properties, the observer's own KNOW-04 prior and what is perceived. No function reads a
role, a trait list or a predator/prey label, and none mutates state. Constants live in one table with their fiction reason.
"""
from __future__ import annotations

import logging
import weakref
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, FrozenSet, Optional, Set, Tuple

from src.cognition.common_knowledge import believed_danger_rank
from src.content.schema import PROPERTY_BANDS
from src.content_semantics.faction import get_faction_id_str
from src.core.food_taboos import BodyFacts, needs_fact, refuses
from src.core.items import food_class
from src.core.species import species_of
from src.engine.behavior_consumers import (
    get_catalog,
    get_entity_signals,
    get_kind_properties,
    get_perception_gate,
)
from src.engine.tactical_threat import coming_for
from src.engine.tile_distance import chebyshev_tile_distance, manhattan_tile_distance
from src.entities.identity_resolver import EntityIdentityResolver, IdentityResolutionError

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


def source_identity(entity: "EntityState") -> Tuple[str, str]:
    """(faction id, identity source) of ``entity`` as the hostility test and the food taboos read them (one resolver); the legacy fallback when it cannot be resolved."""
    try:
        identity = EntityIdentityResolver().resolve(entity)
        return identity.faction_id, identity.source
    except IdentityResolutionError:
        return get_faction_id_str(entity), "legacy_fallback"


class _TabooCache:
    """The taboo lists read from one catalogue instance, and the faction ids already warned about (so a catalogue swap never reads a stale list). Keys are ids, never entities."""

    def __init__(self) -> None:
        self.species: Dict[Optional[str], FrozenSet[str]] = {}
        self.faction: Dict[Optional[str], FrozenSet[str]] = {}
        self.union: Dict[Tuple[Optional[str], Optional[str]], FrozenSet[str]] = {}
        self.warned: Set[str] = set()


_taboo_caches: "weakref.WeakKeyDictionary[Any, _TabooCache]" = weakref.WeakKeyDictionary()


def _cache_for(catalog: Any) -> _TabooCache:
    cache = _taboo_caches.get(catalog)
    if cache is None:
        cache = _taboo_caches[catalog] = _TabooCache()
    return cache


def species_taboos_of(species_id: Optional[str]) -> FrozenSet[str]:
    """The species' own food taboos (default own_species); a kind the catalogue does not declare keeps the default."""
    catalog = get_catalog()
    cache = _cache_for(catalog)
    found = cache.species.get(species_id)
    if found is None:
        species = catalog.get_species(species_id) if species_id else None
        found = cache.species[species_id] = frozenset(species.food_taboos if species is not None else ("own_species",))
    return found


def culture_taboos_of(body: BodyFacts) -> FrozenSet[str]:
    """The taboos the body's culture adds. STAND-IN: no culture content record exists, so this reads the catalogue record of the body's faction (owner #1093 7835620934).
    The ONE place that says where the culture list comes from: a later CultureDefinition changes this function only (``body`` is the facts record, so a culture id can join it). A faction id the
    catalogue does not hold gives no taboos, with one WARNING per id (a gate-world test asserts every placed body resolves to a catalogued id). No faction known: no taboos."""
    faction_id = body.faction
    if not faction_id:
        return frozenset()
    catalog = get_catalog()
    cache = _cache_for(catalog)
    found = cache.faction.get(faction_id)
    if found is None:
        faction = catalog.get_faction(faction_id)
        if faction is None and faction_id not in cache.warned:
            cache.warned.add(faction_id)
            logger.warning("food taboos: faction id %r is not in the catalogue; its bodies get no culture taboos", faction_id)
        found = cache.faction[faction_id] = frozenset(faction.food_taboos if faction is not None else ())
    return found


def body_taboos(body: BodyFacts) -> FrozenSet[str]:
    """A body's food taboos: its species list plus its culture list (memoised per (species, faction) id pair on the catalogue instance's cache)."""
    cache = _cache_for(get_catalog())
    key = (body.species, body.faction)
    found = cache.union.get(key)
    if found is None:
        found = cache.union[key] = species_taboos_of(body.species) | culture_taboos_of(body)
    return found


def facts(body: "EntityState") -> BodyFacts:
    """What a taboo can ask of ``body``: its species and its resolved faction (one resolver, ``source_identity``)."""
    return BodyFacts(species=species_of(body) or None, faction=source_identity(body)[0] or None)


_pair_fallback_reads = 0  # reads the holder could not serve (an entity that is neither of its pair); a gate-world test pins this at 0 over a relation() pass


class _PairFacts:
    """The two entities of ONE relation() call and the facts read from them, so each is resolved at most once per call (item 6 stage R2, tick cost).

    A perf device and nothing more: private, never exported, never accepted or returned by a public function, and dropped when the call returns. It is
    never held across calls or ticks, never stored on an entity or a module (a faction or species can change between calls). It holds the entities as
    they are at the call, so a read through it equals ``facts(entity)`` at that instant. An entity that is neither of the pair is read fresh."""

    __slots__ = ("first", "second", "_first_facts", "_second_facts", "__weakref__")

    def __init__(self, first: "EntityState", second: "EntityState") -> None:
        self.first = first
        self.second = second
        self._first_facts: Optional[BodyFacts] = None
        self._second_facts: Optional[BodyFacts] = None

    def of(self, entity: "EntityState") -> BodyFacts:
        global _pair_fallback_reads
        if entity is self.first:
            if self._first_facts is None:
                self._first_facts = facts(entity)
            return self._first_facts
        if entity is self.second:
            if self._second_facts is None:
                self._second_facts = facts(entity)
            return self._second_facts
        _pair_fallback_reads += 1
        return facts(entity)


def refuses_body(eater: "EntityState", body: "EntityState") -> bool:
    """True when one of the eater's food taboos forbids the body (item 6 stage R2); see ``_refuses_body``."""
    return _refuses_body(eater, body, _PairFacts(eater, body))


def _refuses_body(eater: "EntityState", body: "EntityState", pair: _PairFacts) -> bool:
    """True when one of the eater's food taboos forbids the body: the species list matches OR the culture list matches, read lazily (item 6 stage R2).
    Stage 1 asks the species list of species facts alone (no resolve; a same-species pair ends here). Stage 2 resolves the eater's faction once for its full list and resolves the body's
    faction only when a taboo in that list reads a faction. Nothing is cached per entity."""
    eater_species, body_species = species_of(eater) or None, species_of(body) or None
    species_only_eater, species_only_body = BodyFacts(species=eater_species), BodyFacts(species=body_species)
    if refuses(species_taboos_of(eater_species), species_only_eater, species_only_body):
        return True
    eater_facts = pair.of(eater)
    taboos = body_taboos(eater_facts)
    if not needs_fact(taboos, "faction"):
        return refuses(taboos, species_only_eater, species_only_body)
    return refuses(taboos, eater_facts, pair.of(body))


def refuses_body_kind(eater: "EntityState", body_kind: Optional[str]) -> bool:
    """True when one of the eater's food taboos forbids a body of ``body_kind`` known only by its kind (a carcass key: no faction is known, so only species relations can match)."""
    eater_facts = facts(eater)
    return refuses(body_taboos(eater_facts), eater_facts, BodyFacts(species=body_kind or None))


def can_eat(eater: "EntityState", other: "EntityState") -> bool:
    """True when the living ``other``'s body feeds the eater and none of its food taboos forbids it; see ``_can_eat``."""
    return _can_eat(eater, other, _PairFacts(eater, other))


def _can_eat(eater: "EntityState", other: "EntityState", pair: _PairFacts) -> bool:
    """True when the living ``other``'s body feeds a food class the eater's body can eat (both read from content) and none of the eater's food taboos forbids it (item 6 stage R2; the diet fits first, the cheaper test)."""
    if not other.combat.alive:
        return False
    _, eater_body = get_kind_properties(species_of(eater))
    _, other_body = get_kind_properties(species_of(other))
    if eater_body is None or other_body is None:
        return False
    return bool(set(eater_body.diet or ()) & set(other_body.edible_as or ())) and not _refuses_body(eater, other, pair)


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
    return _appraise(entity, other, _PairFacts(entity, other), night=night, tick=tick)


def _appraise(entity: "EntityState", other: "EntityState", pair: _PairFacts, *, night: bool, tick: Optional[int]) -> Relation:
    if entity.id == other.id or not perceives(entity, other, night=night, tick=tick):
        return Relation.NONE
    # Cheapest gate first; the KNOW-04 capability estimate runs only when every cheaper gate has passed.
    if _can_eat(entity, other, pair) and entity.biological.hunger >= HUNT_HUNGER and can_overcome(entity, other):
        return Relation.PREDATION
    if _can_eat(other, entity, pair):
        if _distance(entity, other) <= THREAT_RANGE and coming_for(other, entity, tick):
            return Relation.THREATENING
        if not can_overcome(entity, other):
            return Relation.WARY
    return Relation.NONE
