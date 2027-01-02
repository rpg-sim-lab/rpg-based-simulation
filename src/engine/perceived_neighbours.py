"""The one query by which a decision sees another body (PERC-02, divergence 2.211).

``perceived_neighbours(subject, state, radius)`` = the radius pre-filter (``get_neighbor_view``: a lodger gets none) -> the sense gate (``appraisal.perceives``: the subject
perceives the body now, through a sense its kind has, against a signal the body gives off; a gate error is not perception) -> the saliency top-k
(``SensoryFilter.filter_saliency``). Saliency runs AFTER the gate, so a body no sense reaches never takes a slot. Read-only; nothing here reaches the state.

A body that hit the subject within the hit window (``attacked_me_recently``) counts as perceived for that window, whatever the gate says: pain locates it. Its position is read for that window only.
It is still inside the radius pre-filter, still not lodged, and alive unless ``include_dead``.

``include_dead`` skips only the alive requirement (the gate is the same): the salience sites that read a body lying in reach (grief, danger) pass it; every other
decision keeps the default, because the dead are never targets or threats.
"""
from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Dict, Iterable, List, Mapping, Tuple

from src.content_semantics.faction import are_entities_hostile
from src.core.busy import foe_of
from src.core.calendar import is_night
from src.core.combat_constants import ENTITY_TARGET_PERCEPTION_RADIUS
from src.core.creature_cards import card_of
from src.engine.body_verdicts import perceives
from src.engine.domain_logic import SimulationDomainLogic
from src.engine.observed_acts import attacked_me_recently
from src.engine.side_defence import noticing_context

if TYPE_CHECKING:
    from src.content_semantics.relation import RelationContext
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext

DEFAULT_RADIUS = 10.0  # tiles: the outer bound of what a decision looks at (engineering; each site keeps its own radius)
DEFAULT_MAX_TARGETS = 5  # the saliency cap every decision site already used


class SensoryFilter:
    """
    Pillar 1.2: Selective Attention.
    Filters the viewport based on saliency to simulate cognitive limits.
    """
    
    @staticmethod
    def filter_saliency(
        subject: EntityState,
        neighbors: List[Tuple[int, EntityState]],
        max_targets: int = 5,
        *,
        tick: int,
        bodies: Mapping[int, EntityState],
    ) -> List[EntityState]:
        """
        Scores neighbors and returns the most salient ones.
        """
        scored: List[Tuple[float, EntityState]] = []
        sx, sy = subject.navigation.position
        
        current_target_id = foe_of(subject)
        
        for _, ent in neighbors:
            score = 0.0
            
            # 1. Proximity (Inverse Distance)
            dist = max(1.0, abs(ent.navigation.position[0] - sx) + abs(ent.navigation.position[1] - sy))
            score += 100.0 / dist
            
            # 2. Hostility: the faction verdict on purpose (CONFLICT-05), not ``relation``, which reads the uncapped set this cap feeds. A wild creature gets none and ranks by distance.
            if ent.combat.alive and are_entities_hostile(subject, ent, noticing_context(subject, ent, distance=dist, tick=tick, bodies=bodies)):
                score += 200.0
                # Nemesis modifier (Domain 4)
                card = card_of(subject.social, ent.id)
                if card.sworn_enemy:
                    score += 500.0

                # Grudge modifier (if damaged by them recently)
                score += card.grudge * 50.0
            
            # 3. Focus (Current Target)
            if ent.id == current_target_id:
                score += 300.0
                
            # 4. State
            if not ent.combat.alive:
                score *= 0.1 # Corpses are low saliency
            
            scored.append((score, ent))
            
        # Sort by score descending
        scored.sort(key=lambda x: x[0], reverse=True)
        
        return [ent for _, ent in scored[:max_targets]]


def noticing_context_for(entity: "EntityState", other: "EntityState", state: "JudgementContext", *, distance: float) -> "RelationContext":
    """``side_defence.noticing_context`` for a noticing site that holds a state. The bodies are read here because a victim named by a danger report
    the body holds is a told identity, not a new sighting."""
    return noticing_context(entity, other, distance=distance, tick=state.tick, bodies=state.entities)


def perceived_neighbours(
    subject: "EntityState",
    state: "JudgementContext",
    radius: float = DEFAULT_RADIUS,
    *,
    max_targets: int = DEFAULT_MAX_TARGETS,
    include_dead: bool = False,
) -> List["EntityState"]:
    """The bodies ``subject`` perceives within ``radius`` now, most salient first, at most ``max_targets``."""
    night = is_night(state.world_time)
    tick = state.tick
    seen = [
        (eid, other)
        for eid, other in SimulationDomainLogic.get_neighbor_view(state, subject, radius=radius)
        if _felt_hit(subject, other, tick, include_dead) or perceives(subject, other, night=night, tick=tick, include_dead=include_dead)
    ]
    return SensoryFilter.filter_saliency(subject, seen, max_targets=max_targets, tick=state.tick, bodies=state.entities)


def _felt_hit(subject: "EntityState", other: "EntityState", tick: int, include_dead: bool) -> bool:
    """True when ``other`` hit ``subject`` within the hit window: the subject knows what hurt it and where the blow came from (the same lodged and alive rules as the gate)."""
    if other.navigation.lodged_in is not None or (not include_dead and not other.combat.alive):
        return False
    return attacked_me_recently(other, subject, tick)


class UncappedPerceived(Tuple["EntityState", ...]):
    """The bodies a subject perceives within a radius now (the default one unless the builder is asked for another), with no saliency cap (so a count over it does not depend on body order).

    A tuple subtype built only by ``uncapped_perceived``: ``judge_power`` takes this type, so a capped list cannot be passed to it by mistake (a ``NewType`` would be erased at run time).
    ``gate`` keeps the perception gate's answers ``judge_power`` asked about other bodies (by id), so the judgements of one reading ask once per body. It
    lives and dies with this set: one observer on one state."""

    gate: Dict[int, bool]

    def __new__(cls, bodies: Iterable["EntityState"], *, _token: object = None) -> "UncappedPerceived":
        """Refuses any build that does not come from ``uncapped_perceived``."""
        if _token is not _BUILDER_TOKEN:
            raise TypeError("build an UncappedPerceived with uncapped_perceived(observer, state)")
        built = super().__new__(cls, bodies)
        built.gate = {}
        return built


_BUILDER_TOKEN = object()


def uncapped_perceived(subject: "EntityState", state: "JudgementContext", radius: float = DEFAULT_RADIUS) -> UncappedPerceived:
    """``perceived_neighbours`` with no saliency cap: the one way to build an ``UncappedPerceived``."""
    return UncappedPerceived(perceived_neighbours(subject, state, radius, max_targets=sys.maxsize), _token=_BUILDER_TOKEN)


def perceived_hostiles(
    entity: "EntityState",
    state: "JudgementContext",
    radius: float = ENTITY_TARGET_PERCEPTION_RADIUS,
    *,
    max_targets: int = DEFAULT_MAX_TARGETS,
) -> List["EntityState"]:
    """The live neighbours the subject perceives, within ``radius`` and the saliency cap (by default the target-perception ones), that the catalog calls hostile to `entity`.

    The faction verdict only, as the name says: a wild creature gets none, so prey and predators are not listed here (``hostility.relation`` answers for those)."""
    neighbors = perceived_neighbours(entity, state, radius, max_targets=max_targets)
    ex, ey = entity.navigation.position
    return [
        n for n in neighbors
        if n.combat.alive and are_entities_hostile(entity, n, noticing_context_for(
            entity, n, state, distance=abs(n.navigation.position[0] - ex) + abs(n.navigation.position[1] - ey)))
    ]
