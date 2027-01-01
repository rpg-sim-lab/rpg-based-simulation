"""The read-only verdicts about a pair of bodies that other decision modules build on: does A perceive B, may A eat B, does A's faction rate B hostile.

A leaf module (it imports neither ``appraisal``, ``tactical_threat`` nor ``hostility``), so the power seam can read these without an import cycle. ``appraisal`` and ``hostility`` import the names back. Nothing mutates state.
"""
from __future__ import annotations

import logging
import weakref
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, FrozenSet, Optional, Set, Tuple

from src.content.danger_settings import danger_settings
from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.content_semantics.relation import RelationContext
from src.core.busy import foe_of
from src.core.food_taboos import BodyFacts, needs_fact, refuses
from src.core.species import species_of
from src.engine.behavior_consumers import (
    get_catalog,
    get_entity_signals,
    get_kind_properties,
    get_perception_gate,
)
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.observed_acts import attacked_me_recently, attacking_me, coming_for
from src.engine.tile_distance import chebyshev_tile_distance, manhattan_tile_distance
from src.entities.identity_resolver import (
    EntityIdentityResolver,
    IdentityResolutionError,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from src.core.state import EntityState

PERSON_TRAIT = "person"  # the declared trait of a kind of people (data/content/foundation/traits.yaml; owner #1093 7859255892)
TOOL_USER_TRAIT = "tool_user"  # the declared trait of a kind that can take tools to a node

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


def _defend_weight(entity: "EntityState") -> float:
    archetype_id = entity.identity.properties.get("archetype_id")
    archetype = get_catalog().get_entity_archetype(archetype_id) if archetype_id else None
    return 0.0 if archetype is None else float(archetype.defend_weight)


def own_side_help_weight(entity: "EntityState") -> float:
    """How strongly the body stands for its side: its archetype's ``defend_weight`` (``entity_archetypes.yaml``) times its life stage's answer factor, 0 for a body with no archetype.
    The one strength behind a report's factor, the motive against a body whose only offence is that it attacked the subject's side, and the tie
    permission against that body (``appraisal.strong_enough_to_stand``)."""
    return _defend_weight(entity) * danger_settings().life_stage_answer_factor[entity.identity.life_stage]


class _TabooCache:
    """The taboo lists read from one catalogue instance, and the faction ids already warned about (so a catalogue swap never reads a stale list). Keys are ids, never entities."""

    def __init__(self) -> None:
        self.species: Dict[Optional[str], FrozenSet[str]] = {}
        self.faction: Dict[Optional[str], FrozenSet[str]] = {}
        self.kinds: Dict[str, BodyFacts] = {}
        self.union: Dict[Tuple[Optional[str], Optional[str]], FrozenSet[str]] = {}
        self.pair: Dict[Tuple[Optional[str], Optional[str]], Tuple[bool, bool]] = {}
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


def kind_facts(species_id: Optional[str]) -> BodyFacts:
    """What a kind id alone answers: its species, whether it is a kind of people and whether it uses tools. THE one constructor of kind-only facts, so no reader can leave a trait fact unfilled.
    No id gives no facts; an id the catalogue does not hold keeps its species (own_species still matches) and leaves ``people`` and ``tool_user`` unknown."""
    if not species_id:
        return BodyFacts()
    catalog = get_catalog()
    cache = _cache_for(catalog)
    found = cache.kinds.get(species_id)
    if found is None:
        species = catalog.get_species(species_id)
        traits = None if species is None else species.natural_traits
        found = cache.kinds[species_id] = BodyFacts(
            species=species_id,
            people=None if traits is None else PERSON_TRAIT in traits,
            tool_user=None if traits is None else TOOL_USER_TRAIT in traits,
        )
    return found


def facts(body: "EntityState") -> BodyFacts:
    """What a taboo can ask of ``body``: the facts of its kind and its resolved faction (one resolver, ``source_identity``)."""
    return replace(kind_facts(species_of(body)), faction=source_identity(body)[0] or None)


def species_pair(eater_species: Optional[str], body_species: Optional[str]) -> Tuple[bool, bool]:
    """(the eater kind's diet fits the body kind's edibility, the eater kind's own species taboos forbid the body kind): both are pure functions of the catalogue and the two kind ids,
    so they are memoised per ordered kind pair on the catalogue instance's cache (the same lifetime as ``body_taboos``). The keys are the kind ids the uncached code passed to
    ``get_kind_properties`` (``species_of`` of each body, an empty id meaning none). Nothing entity-specific is held here: the alive check, and every taboo that reads a faction, stay per call."""
    cache = _cache_for(get_catalog())
    key = (eater_species, body_species)
    found = cache.pair.get(key)
    if found is None:
        _, eater_body = get_kind_properties(eater_species)
        _, other_body = get_kind_properties(body_species)
        fits = eater_body is not None and other_body is not None and bool(set(eater_body.diet or ()) & set(other_body.edible_as or ()))
        refused = refuses(species_taboos_of(eater_species), kind_facts(eater_species), kind_facts(body_species))
        found = cache.pair[key] = (fits, refused)
    return found


def _culture_refuses(eater: "EntityState", body: "EntityState", eater_species: Optional[str], body_species: Optional[str]) -> bool:
    """Stage 2 of the food-taboo test, for a pair the species list does not already refuse: resolve the eater's faction once for its full list (species plus culture), and the body's faction
    only when a taboo in that list reads a faction. Nothing is cached per entity."""
    eater_facts = facts(eater)
    taboos = body_taboos(eater_facts)
    if not needs_fact(taboos, "faction"):
        return refuses(taboos, kind_facts(eater_species), kind_facts(body_species))
    return refuses(taboos, eater_facts, facts(body))


def refuses_body(eater: "EntityState", body: "EntityState") -> bool:
    """True when one of the eater's food taboos forbids the body: the species list matches OR the culture list matches, read lazily (item 6 stage R2).
    Stage 1 is the memoised species pair (no resolve; a same-species pair ends here); stage 2 is ``_culture_refuses``."""
    eater_species, body_species = species_of(eater) or None, species_of(body) or None
    return species_pair(eater_species, body_species)[1] or _culture_refuses(eater, body, eater_species, body_species)


def refuses_body_kind(eater: "EntityState", body_kind: Optional[str]) -> bool:
    """True when one of the eater's food taboos forbids a body of ``body_kind`` known only by its kind (a carcass key: no faction is known, so only the kind's own facts, its species and whether it is a person, can match)."""
    eater_facts = facts(eater)
    return refuses(body_taboos(eater_facts), eater_facts, kind_facts(body_kind))


def can_eat(eater: "EntityState", other: "EntityState") -> bool:
    """True when the living ``other``'s body feeds a food class the eater's body can eat (both read from content) and none of the eater's food taboos forbids it (item 6 stage R2; the diet fits first, the cheaper test).
    The diet fit and the species taboos are the memoised ``species_pair``; only a taboo that reads a faction resolves anything per call."""
    if not other.combat.alive:
        return False
    eater_species, other_species = species_of(eater) or None, species_of(other) or None
    fits, species_refused = species_pair(eater_species, other_species)
    return fits and not species_refused and not _culture_refuses(eater, other, eater_species, other_species)


WILD_ALIGNMENT = "wild"  # the alignment bucket of the factions animals belong to (wild_beast_pack, wild_fauna)


def is_engaged(entity: "EntityState", other: "EntityState", tick: Optional[int] = None) -> bool:
    """True when ``entity`` itself targets ``other`` (its own intent), or either hit the other within ``engagement_hold_ticks`` (the typed hit record both ways; data, at least the longest default attack interval), or ``other``'s swing at ``entity`` is under way (``attacking_me``), or ``other`` is coming
    for ``entity`` (``coming_for``: its last step closed the distance within THREAT_RANGE and within ``closing_recent_ticks`` of the tick, or it hit within the window). The OTHER's task is never read (PERC-02b: a body's intent is not
    observable); a hostile that just came up beside the subject still holds the subject's stored step (CONFLICT-04, divergence 2.89). With no ``tick`` only the entity's own target reads (``coming_for`` is False without a tick)."""
    if foe_of(entity) == other.id:
        return True
    if tick is not None:
        hold = engagement_hold_ticks()  # the data value (>= the longest default attack interval, validated at load), not the 10-tick window: a hit holds the pair across the attacker's cadence
        if attacked_me_recently(entity, other, tick, hold) or attacking_me(other, entity, tick, hold):  # its own swing is its own target, read above
            return True
    return coming_for(other, entity, tick)


def is_wild_creature(entity: "EntityState") -> bool:
    """True for a creature that eats and belongs to a faction of the wild alignment (an animal, not a people or a monster).

    Properties only: a body diet and the faction's alignment bucket, read from content; no kind list and no predator label."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or not body.diet:
        return False
    return get_faction_semantics_service().get_alignment_bucket(source_identity(entity)[0]) == WILD_ALIGNMENT


def relation_context(entity: "EntityState", other: "EntityState", *, distance: float, engaged: bool) -> RelationContext:
    """The faction relation context of the pair, with the distance and the engagement given by the caller."""
    # `intruding` is left unset (None): see the note in LegalityServiceV2.verify_attack_legality (engine/legality.py).
    return RelationContext(distance=distance, combat_engaged=engaged, source_species=species_of(entity), target_species=species_of(other))


def faction_hostile(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, night: bool, tick: Optional[int]) -> bool:
    """True when ``entity`` perceives ``other`` (alive, passes the perception gate) and the faction semantics rate it hostile.

    ``source`` is ``source_identity(entity)`` when the caller tests many neighbours of one entity."""
    if not perceives(entity, other, night=night, tick=tick):
        return False
    dist = float(manhattan_tile_distance(entity.navigation.position, other.navigation.position))
    return _rated_hostile(entity, other, relation_context(entity, other, distance=dist, engaged=is_engaged(entity, other, tick)), source)


def faction_hostile_in(
    entity: "EntityState", other: "EntityState", context: RelationContext, *, night: bool, tick: Optional[int],
) -> bool:
    """``faction_hostile`` with the relation context given. A caller that compares several bodies passes ONE context for all of them (the
    power judgement's company count), so the verdicts differ by faction only."""
    if not perceives(entity, other, night=night, tick=tick):
        return False
    return _rated_hostile(entity, other, context, None)


def _rated_hostile(entity: "EntityState", other: "EntityState", context: RelationContext, source: Optional[Tuple[str, str]]) -> bool:
    """The faction semantics' verdict for a pair already known to perceive."""
    if is_wild_creature(entity) or is_wild_creature(other):
        return False  # decision 47: a wild creature is regarded by appraisal, never by faction verdict
    source_faction = (source or source_identity(entity))[0]
    target_faction = source_identity(other)[0]
    return bool(get_faction_semantics_service().is_hostile_compat(source_faction, target_faction, context))
