"""Decisions 44 to 49 in the tactical pass: who a creature treats as a target, the move away from a threat, and a carcass its hunger goal points at.

Pure builders of ``EntityUpdate`` and a classifier; they read the acting entity and what it perceives and write nothing.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose, purpose_of, ungated_purpose
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine.appraisal import Relation
from src.engine.hostility import ATTACK_RELATIONS, relation
from src.engine.positioning import PositioningService
from src.engine.tactical_destinations import retreat_destination
from src.strategy.destination_suppression import propose_target

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.engine.judgement_context import JudgementContext
    from src.engine.perceived_neighbours import UncappedPerceived


class Neighbourhood(NamedTuple):
    """The perceived neighbours of one entity by how it regards them: attack targets, creatures coming for it, and creatures it is wary of."""

    hostiles: List["EntityState"]
    threatening: List["EntityState"]
    wary: List["EntityState"]
    hostile_identity_sources: Dict[int, str]


def classify_neighbours(
    entity: "EntityState", neighbors: Sequence["EntityState"], source: Tuple[str, str], state: "JudgementContext",
    perceived: Optional["UncappedPerceived"] = None,
) -> Neighbourhood:
    """Sorts ``neighbors`` by ``hostility.relation``: FACTION_HOSTILE, PREDATION and SIDE_ATTACKER are attack targets; THREATENING and WARY are avoided and
    never enter the hostile list (a plant-eater must never treat a wolf as an engagement target)."""
    hood = Neighbourhood([], [], [], {})
    for n in neighbors:
        rel = relation(entity, n, source, state=state, perceived=perceived)
        if rel in ATTACK_RELATIONS:
            hood.hostiles.append(n)
            hood.hostile_identity_sources[n.id] = source[1]
        elif rel is Relation.THREATENING:
            hood.threatening.append(n)
        elif rel is Relation.WARY:
            hood.wary.append(n)
    return hood


def _flight_update(entity: "EntityState", where: Tuple[float, float], reason: str, strat_up: Any, navigation: NavigationUpdate) -> EntityUpdate:
    """The flight update around a ready navigation update: the move task to ``where`` with its ``reason``, and the strategic update the caller carries."""
    return EntityUpdate(
        entity_id=entity.id, strategic=strat_up, navigation=navigation,
        task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_position": where, "reason": reason}),
    )


def _retreat(entity: "EntityState", where: Tuple[float, float], reason: str, strat_up: Any, purpose: TargetPurpose) -> EntityUpdate:
    """The flight update to a tile that came through the gate. ``purpose`` is the caller's bound name (the gate's argument), stored with the target as gated."""
    return _flight_update(entity, where, reason, strat_up, NavigationUpdate(target_set=where, movement_mode_set=MovementMode.RETREAT, target_purpose_set=purpose, target_gated_set=True))


def _retreat_hold(entity: "EntityState", reason: str, strat_up: Any) -> EntityUpdate:
    """The flight update with no tile to flee to: the subject holds its own tile (a by-value write that skipped the gate, stored with `ungated_purpose` and as NOT gated)."""
    where = entity.navigation.position
    return _flight_update(entity, where, reason, strat_up, NavigationUpdate(target_set=where, movement_mode_set=MovementMode.RETREAT, target_purpose_set=ungated_purpose(entity, MovementMode.RETREAT), target_gated_set=False))


def flight_from(
    state: "AuthoritativeState", entity: "EntityState", threats: Sequence["EntityState"], reason: str, strat_up: Any
) -> EntityUpdate:
    """The move that carries out a won flight (``FLEE_THREAT``: a decided flight) or keeping away (``KEEP_DISTANCE``: not a flight) from ``threats``.
    A flight from a ranged attacker takes cover when there is some; with no tile to go to the subject holds its own."""
    purpose = purpose_of(entity, None, MovementMode.RETREAT)
    ranged = [t for t in threats if t.combat.range > 2] if reason == "FLEE_THREAT" else []
    if ranged:
        cover = PositioningService.find_nearest_cover(entity, ranged[0], state)
        if cover and cover != entity.navigation.position and propose_target(entity, cover, state.tick, purpose) is not None:
            return _retreat(entity, cover, reason, strat_up, purpose)
    away = retreat_destination(state, entity, threats, purpose)
    if away is None:
        return _retreat_hold(entity, reason, strat_up)
    return _retreat(entity, away, reason, strat_up, purpose)


def eat_at_hunger_corpse(entity: "EntityState", state: "AuthoritativeState", project: Any, objective: Any) -> Optional[EntityUpdate]:
    """Arrived at a carcass the hunger goal pointed at: eat where it lies (the corpse id rides in the payload), else None. A hunger objective that
    names a node, a building or a creature is not about a carcass."""
    if getattr(project, "kind", "") != "hunger" or objective.target_entity_id is not None or objective.target is None:
        return None
    try:
        corpse = state.corpses.get(int(objective.target))
    except ValueError:
        return None
    if corpse is None:
        return None
    return EntityUpdate(entity_id=entity.id, task=TaskUpdate(
        work_kind_set="ENTITY_ACT", payload_set={"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": corpse.id}))
