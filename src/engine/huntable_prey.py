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
from src.engine.way_in_range import way_in_range

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext


def hungry_enough_to_hunt(entity: "EntityState") -> bool:
    """A body's hunger allows a hunt. Below this line it looks for no game and a remembered place of it says nothing to the body."""
    return entity.biological.hunger >= HUNT_HUNGER


def no_longer_prey(entity: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when ``entity`` is hungry enough to hunt, perceives ``other`` now inside its home range, and would no longer hunt it (``huntable_prey``, the one definition of prey): its company or
    strength has turned the appraisal. One it does not perceive or that has left the range, and a body too fed to hunt, are not judged."""
    if not hungry_enough_to_hunt(entity) or not way_in_range(entity, other.navigation.position):
        return False
    wide = uncapped_perceived(entity, state, radius=get_perception_gate().sight_bound(entity))
    return any(seen.id == other.id for seen in wide) and all(prey.id != other.id for prey in huntable_prey(entity, state))


def huntable_prey(entity: "EntityState", state: "JudgementContext") -> Tuple["EntityState", ...]:
    """The bodies ``entity`` perceives now that it would hunt (its hunger allows a hunt, relation PREDATION, inside its home range), nearest first, ties by id.

    Only a body whose hunger allows a hunt pays for the wide look. The prey is picked out of the uncapped set before the nearest is taken, and the companions of both
    sides are counted over that same set."""
    if not hungry_enough_to_hunt(entity):
        return ()
    wide = uncapped_perceived(entity, state, radius=get_perception_gate().sight_bound(entity))
    prey = [
        other for other in wide
        if can_eat(entity, other) and way_in_range(entity, other.navigation.position) and relation(entity, other, state=state, perceived=wide) is Relation.PREDATION
    ]
    return tuple(sorted(prey, key=lambda other: (manhattan_tile_distance(entity.navigation.position, other.navigation.position), other.id)))
