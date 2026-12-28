"""Who a body stands up for, and whether another body attacked one of them (CONFLICT-03, defending one's own side).

The one answer behind the relation, the permission to strike, the goal and the end of a report, and whether a noticing site counts an intruder. It is worked out from the danger reports a body holds; nothing is stored.
A leaf over ``body_verdicts``: it imports neither ``hostility`` nor ``danger_reports``, which both ask it.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Mapping

from src.content_semantics.faction import get_faction_semantics_service
from src.content_semantics.relation import RelationContext
from src.core.calendar import is_night
from src.core.species import species_of
from src.engine.body_verdicts import (
    is_engaged,
    is_wild_creature,
    perceives,
    source_identity,
)

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext


def _same_group(holder: "EntityState", other: "EntityState") -> bool:
    """Whom ``holder`` never strikes for this reason: its own faction; for a wild creature, its own kind within the faction. Peace protects a victim, not an attacker."""
    if source_identity(holder)[0] != source_identity(other)[0]:
        return False
    return not is_wild_creature(holder) or species_of(holder) == species_of(other)


def on_own_side(holder: "EntityState", victim: "EntityState") -> bool:
    """True when ``holder`` stands up for ``victim``: its own group, or a faction the catalogue rates free of hostility and trusted to any degree.

    A wild creature's side is its own kind within its faction, and no other body counts a wild creature as its own side."""
    if _same_group(holder, victim):
        return is_wild_creature(holder) or not is_wild_creature(victim)
    if is_wild_creature(holder) or is_wild_creature(victim):
        return False
    row = get_faction_semantics_service().relationship(source_identity(holder)[0], source_identity(victim)[0])
    return row is not None and row.axes.get("hostility") == "none" and row.axes.get("trust") not in (None, "none")


def struck_my_side(holder: "EntityState", other: "EntityState", bodies: Mapping[int, "EntityState"]) -> bool:
    """True when ``holder`` holds a report that names ``other``, not of its own group, as the attacker of a body on its own side. Wild or not.

    A victim gone from ``bodies`` is on nobody's side."""
    return _named_on_own_side(holder, other, bodies) and not _same_group(holder, other)  # the reports first: most bodies hold none


def attacked_my_side(holder: "EntityState", other: "EntityState", bodies: Mapping[int, "EntityState"]) -> bool:
    """``struck_my_side`` when one of the two is a wild creature: the reason to fight that the report itself gives.

    Fights between people are the factions' matter and get no reason here."""
    return struck_my_side(holder, other, bodies) and (is_wild_creature(holder) or is_wild_creature(other))


def perceives_attacker_of_my_side(holder: "EntityState", other: "EntityState", state: "JudgementContext", *, wild_only: bool) -> bool:
    """True when ``holder`` perceives ``other`` and holds a report that it struck its side: ``attacked_my_side`` when ``wild_only``, else ``struck_my_side``.
    The reason only: strength is not asked."""
    reason = attacked_my_side if wild_only else struck_my_side
    return reason(holder, other, state.entities) and perceives(holder, other, night=is_night(state.world_time), tick=state.tick)


def _named_on_own_side(holder: "EntityState", other: "EntityState", bodies: Mapping[int, "EntityState"]) -> bool:
    """True when a report ``holder`` holds, seen or heard, names ``other`` as the attacker of a body on its own side."""
    return any(victim_id in bodies and on_own_side(holder, bodies[victim_id]) for victim_id in holder.cognition.memory.attack_victims_by(other.id))


def noticing_context(entity: "EntityState", other: "EntityState", *, distance: float, tick: int, bodies: Mapping[int, "EntityState"]) -> RelationContext:
    """The relation context of a site that only notices a danger (ch04, "Whom a body goes to fight"; divergence 2.293). Asked as if a fight were on, so
    a hostile and a contextual threat count as far as the site looks. An intruder label speaks of ground, not danger: it counts only in a real fight
    with the body itself (``is_engaged``) or, as far as the body knows, with its own side (a live report). It permits no strike. The six noticing sites
    ask ``are_entities_hostile`` with this context, so they keep one answer."""
    intruding = None if is_engaged(entity, other, tick) or _named_on_own_side(entity, other, bodies) else False
    return RelationContext(distance=distance, combat_engaged=True, intruding=intruding)
