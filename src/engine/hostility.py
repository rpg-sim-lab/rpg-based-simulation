"""The one test for "this neighbour is a perceived hostile or appraised as prey, threat or danger" (CONFLICT-04, decisions 44-49).

The tactical pass builds its ``hostiles`` list with it and the movement layer asks it for the engaged adjacent hostile that makes a
stored-target step a non-decision, so the decision layer and the movement layer cannot disagree about who is a hostile.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.content_semantics.faction import (
    get_faction_id_str,
    get_faction_semantics_service,
)
from src.content_semantics.relation import RelationContext
from src.core.calendar import is_night
from src.core.species import species_of
from src.engine.appraisal import Relation, appraise, can_eat, perceives
from src.engine.behavior_consumers import get_kind_properties
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.serves import TRADES_TRAIT
from src.engine.tactical_threat import attacked_me_recently, coming_for
from src.engine.tile_distance import manhattan_tile_distance
from src.entities.identity_resolver import (
    EntityIdentityResolver,
    IdentityResolutionError,
)

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState


ATTACK_RELATIONS = frozenset({Relation.FACTION_HOSTILE, Relation.PREDATION})
WILD_ALIGNMENT = "wild"  # the alignment bucket of the factions animals belong to (wild_beast_pack, wild_fauna)


def source_identity(entity: "EntityState") -> Tuple[str, str]:
    """(faction id, identity source) of ``entity`` as the hostility test reads them; legacy fallback when it cannot be resolved."""
    try:
        identity = EntityIdentityResolver().resolve(entity)
        return identity.faction_id, identity.source
    except IdentityResolutionError:
        return get_faction_id_str(entity), "legacy_fallback"


def is_engaged(entity: "EntityState", other: "EntityState", tick: Optional[int] = None) -> bool:
    """True when ``entity`` itself targets ``other`` (its own intent), or either hit the other within ``engagement_hold_ticks`` (the typed hit record both ways; data, at least the longest default attack interval), or ``other`` is coming
    for ``entity`` (``coming_for``: its last step closed the distance within THREAT_RANGE and within ``closing_recent_ticks`` of the tick, or it hit within the window). The OTHER's task is never read (PERC-02b: a body's intent is not
    observable); a hostile that just came up beside the subject still holds the subject's stored step (CONFLICT-04, divergence 2.89). With no ``tick`` only the entity's own target reads (``coming_for`` is False without a tick)."""
    if entity.task.payload.get("target_id") == other.id:
        return True
    if tick is not None:
        hold = engagement_hold_ticks()  # the data value (>= the longest default attack interval, validated at load), not the 10-tick window: a hit holds the pair across the attacker's cadence
        if attacked_me_recently(entity, other, tick, hold) or attacked_me_recently(other, entity, tick, hold):
            return True
    return coming_for(other, entity, tick)


def recently_fought(entity: "EntityState", other: "EntityState", tick: Optional[int]) -> bool:
    """True when either hit the other within ``ATTACKED_RECENTLY_WINDOW_TICKS`` (``attacked_me_recently``, read both ways, so a fed attacker repositioning between blows still counts).
    The victim's typed hit record only: no task is read, because an attempted attack always names its own target and would permit itself. A caller with no tick reads nothing."""
    return tick is not None and (attacked_me_recently(entity, other, tick) or attacked_me_recently(other, entity, tick))


def is_wild_creature(entity: "EntityState") -> bool:
    """True for a creature that eats and belongs to a faction of the wild alignment (an animal, not a people or a monster).

    Properties only: a body diet and the faction's alignment bucket, read from content; no kind list and no predator label."""
    _, body = get_kind_properties(species_of(entity))
    if body is None or not body.diet:
        return False
    return get_faction_semantics_service().get_alignment_bucket(source_identity(entity)[0]) == WILD_ALIGNMENT


def faction_hostile(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, night: bool, tick: Optional[int]) -> bool:
    """True when ``entity`` perceives ``other`` (alive, passes the perception gate) and the faction semantics rate it hostile.

    ``source`` is ``source_identity(entity)`` when the caller tests many neighbours of one entity."""
    if not perceives(entity, other, night=night, tick=tick):
        return False
    if is_wild_creature(entity) or is_wild_creature(other):
        return False  # decision 47: a wild creature is regarded by appraisal, never by faction verdict
    dist = manhattan_tile_distance(entity.navigation.position, other.navigation.position)
    # `intruding` is left unset (None): see the note in LegalityServiceV2.verify_attack_legality (engine/legality.py).
    context = RelationContext(
        distance=float(dist),
        combat_engaged=is_engaged(entity, other, tick),
        source_species=species_of(entity),
        target_species=species_of(other),
    )
    source_faction = (source or source_identity(entity))[0]
    try:
        target_faction = EntityIdentityResolver().resolve(other).faction_id
    except IdentityResolutionError:
        target_faction = get_faction_id_str(other)
    return bool(get_faction_semantics_service().is_hostile_compat(source_faction, target_faction, context))


def relation(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, night: bool, tick: Optional[int]) -> Relation:
    """How ``entity`` regards ``other`` (decisions 47 and 49): faction hostility first, then the appraisal from properties.

    "Appraisal for all, faction for people": a faction verdict wins; otherwise PREDATION, THREATENING, WARY or NONE."""
    if faction_hostile(entity, other, source, night=night, tick=tick):
        return Relation.FACTION_HOSTILE
    if not (can_eat(entity, other) or can_eat(other, entity)):
        return Relation.NONE  # neither body feeds the other (this covers one's own kind unless declared eats_own_kind): nothing to appraise, and the perception gate is not run a second time
    appraised = appraise(entity, other, night=night, tick=tick)
    if appraised is Relation.PREDATION and _both_people(entity, other) and get_faction_id_str(entity) == get_faction_id_str(other):
        return Relation.NONE  # ruling A (CONFLICT-05): a faction does not hunt its own members, and the block applies only between two people-kinds
    return appraised


def _keeps_coin_and_trades(entity: "EntityState") -> bool:
    """True for a people-kind: its species carries the coin-and-trade trait, read from the same catalogue accessor as the diet gate."""
    species, _ = get_kind_properties(species_of(entity))
    return species is not None and TRADES_TRAIT in species.natural_traits


def _both_people(entity: "EntityState", other: "EntityState") -> bool:
    return _keeps_coin_and_trades(entity) and _keeps_coin_and_trades(other)


def perceived_hostile(entity: "EntityState", other: "EntityState", source: Optional[Tuple[str, str]] = None, *, night: bool, tick: Optional[int]) -> bool:
    """True when ``other`` is an attack target of ``entity``: a faction hostile or prey it hunts. WARY and THREATENING are not (they are
    avoided, never engaged), so they never enter the hostile list."""
    return relation(entity, other, source, night=night, tick=tick) in ATTACK_RELATIONS


def is_feeding_kill(state: "AuthoritativeState", attacker_id: Optional[int], victim: "EntityState") -> bool:
    """True when the death of ``victim`` was a kill to eat (decision 48): its killer appraised it as PREDATION, and no faction verdict made it a
    fight between peoples. Killing a person a faction rates hostile, slaughter beyond need and group fights are not feeding kills and still count
    toward trauma (ENV-07)."""
    killer = state.entities.get(attacker_id) if attacker_id is not None else None
    return killer is not None and relation(killer, victim, night=is_night(state.world_time), tick=state.tick) is Relation.PREDATION


def attack_allowed(attacker: "EntityState", target: "EntityState", faction_verdict: bool, *, night: bool, tick: Optional[int]) -> bool:
    """Decisions 44 and 47, CONFLICT-03: permission to attack is a fact about the PAIR and holds both ways. An attack the factions refuse (``faction_verdict`` False) is still
    permitted when either party hit the other within the recent-hit window (a typed record read both ways, never a task) or EITHER party appraises the other as PREDATION: the hunter may strike what it hunts, and what is hunted may strike its hunter. The target's current task
    never decides permission (a predator between blows carries no target, and its prey must still be allowed to hit back); whether the prey CHOOSES to strike is the decision
    layer's. ``night`` (the caller's ``is_night(state.world_time)``) and ``tick`` (the caller's tick, which dates the signals the perception gate reads: a body that just moved reads
    moving) are required, so the legality of an attack judges perception by the same clock as the decision."""
    if is_wild_creature(attacker) or is_wild_creature(target):
        faction_verdict = False  # decision 47: appraisal decides alone when a wild creature is on either side
    if faction_verdict or recently_fought(attacker, target, tick):
        return True  # a recent hit either way is a fact about the pair, the same from both sides
    return Relation.PREDATION in (relation(attacker, target, night=night, tick=tick), relation(target, attacker, night=night, tick=tick))
