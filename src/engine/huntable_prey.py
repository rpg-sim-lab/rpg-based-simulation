"""The prey a body's own senses give it (ch02, the reach of a hunt; PERC-02, SURV-06).

Noticing is the reach: a hunt may start on any prey the body perceives, however far its senses carry. One test for the hunt step, the early waking and the
memory of where game was last noticed, so the three cannot disagree. Read-only, no RNG.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Tuple

from src.engine.appraisal import HUNT_HUNGER, Relation, can_eat
from src.engine.behavior_consumers import get_perception_gate
from src.engine.hostility import relation
from src.engine.perceived_neighbours import uncapped_perceived
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext


def _in_home_range(entity: "EntityState", position: Tuple[float, float]) -> bool:
    """A territorial animal hunts within its own range: past its leash radius the tactical pass returns it home before any objective is pursued."""
    nav = entity.navigation
    if not nav.leash_radius or nav.leash_radius <= 0 or nav.home_position is None:
        return True
    return abs(position[0] - nav.home_position[0]) + abs(position[1] - nav.home_position[1]) <= nav.leash_radius


def huntable_prey(entity: "EntityState", state: "JudgementContext") -> Tuple["EntityState", ...]:
    """The bodies ``entity`` perceives now that it would hunt (its hunger allows a hunt, relation PREDATION, inside its home range), nearest first, ties by id.

    Only a body whose hunger allows a hunt pays for the wide look. The prey is picked out of the uncapped set before the nearest is taken, and the companions of both
    sides are counted over that same set."""
    if entity.biological.hunger < HUNT_HUNGER:
        return ()
    wide = uncapped_perceived(entity, state, radius=get_perception_gate().sight_bound(entity))
    prey = [
        other for other in wide
        if can_eat(entity, other) and _in_home_range(entity, other.navigation.position) and relation(entity, other, state=state, perceived=wide) is Relation.PREDATION
    ]
    return tuple(sorted(prey, key=lambda other: (manhattan_tile_distance(entity.navigation.position, other.navigation.position), other.id)))
