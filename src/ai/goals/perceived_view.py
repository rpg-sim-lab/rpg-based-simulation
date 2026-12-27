"""What a decision above the engine layer sees of other bodies: the perceived-neighbours query, the held-target perception test and the noticing context, for the strategic systems (PERC-02b).

The systems layer may not import the engine outside pinned exceptions; the ai goals layer may, and the systems already import from it. These are thin wrappers over
``src.engine.perceived_neighbours``, ``src.engine.appraisal.perceives`` and ``src.engine.perceived_neighbours.noticing_context_for``: no rule lives here.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

from src.core.calendar import is_night
from src.engine.appraisal import perceives
from src.engine.perceived_neighbours import (
    noticing_context_for as _noticing_context_for,
)
from src.engine.perceived_neighbours import perceived_neighbours

if TYPE_CHECKING:
    from src.content_semantics.relation import RelationContext
    from src.core.state import AuthoritativeState, EntityState


def perceived_nearby(entity: "EntityState", state: "AuthoritativeState", radius: float, *, include_dead: bool = False) -> List["EntityState"]:
    """The bodies ``entity`` perceives within ``radius`` now (``perceived_neighbours``), most salient first."""
    return perceived_neighbours(entity, state, radius, include_dead=include_dead)


def perceived_nearby_with_ids(entity: "EntityState", state: "AuthoritativeState", radius: float, *, include_dead: bool = False) -> List[Tuple[int, "EntityState"]]:
    """``perceived_nearby`` as (id, body) pairs, the shape the concern-intake salience scan reads."""
    return [(n.id, n) for n in perceived_nearby(entity, state, radius, include_dead=include_dead)]


def held_target_perceived(hero: "EntityState", state: "AuthoritativeState", target: "EntityState") -> bool:
    """True when ``hero`` perceives its held entity target now: the same gate as a decision, a body lying in reach counts (only the alive requirement is skipped)."""
    return perceives(hero, target, night=is_night(state.world_time), tick=state.tick, include_dead=True)


def noticing_context_for(entity: "EntityState", other: "EntityState", state: "AuthoritativeState", *, distance: float) -> "RelationContext":
    """The relation context of a site that only notices a danger (``perceived_neighbours.noticing_context_for``)."""
    return _noticing_context_for(entity, other, state, distance=distance)
