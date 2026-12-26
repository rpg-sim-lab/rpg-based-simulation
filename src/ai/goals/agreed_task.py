"""The goal of a helper that agreed to take on an asker's task: a walk to the told place, weighed like any other goal, and the end of that walk.

Only the helper's own entry and own social memory are read, never the asker's state (``src.engine.agreed_task_phase`` keeps the entry)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.ai.goals.base import GoalScore, GoalScorer
from src.content.ask_settings import ask_settings
from src.core.agreed_task import agreed_target_id, current_agreed_task
from src.core.arrival import has_arrived
from src.core.navigation_purpose import objective_walk_purpose
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveStatus, ProjectStatus
from src.strategy.destination_suppression import propose_target

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState


def _trust_in(helper: "EntityState", asker_id: int) -> float:
    """The helper's trust in the asker, 0 to 1: the bond's sentiment mapped from -1..1, else its trust history, else one half."""
    bond = helper.social.bonds.get(asker_id)
    if bond:
        return float((bond.sentiment + 1.0) / 2.0)
    return float(helper.social.trust_history.get(asker_id, 0.5))


class AgreedTaskScorer(GoalScorer):
    """Bids for the walk to the told place of the helper's current agreed task; no kind or species is named."""

    def score(self, entity: "EntityState", state: "AuthoritativeState") -> GoalScore:
        """The walk to the told place, or 0 with no live entry, no place, one already there, or a walk the body has given up on."""
        none = GoalScore(kind=GoalKind.AGREED_TASK, utility=0.0)
        entry = current_agreed_task(entity, state.tick)
        place = None if entry is None else entry.task.place
        if entry is None or place is None or has_arrived(entity.navigation.position, place):
            return none
        # The walk's purpose, whatever project is current: a give-up of this walk is filed under it. The place may be a building or a node, so no open-tile test.
        if propose_target(entity, place, state.tick, objective_walk_purpose(GoalKind.AGREED_TASK)) is None:
            return none
        settings = ask_settings()
        utility = settings.help_bid_base + settings.help_bid_per_trust * _trust_in(entity, entry.asker_id)
        return GoalScore(kind=GoalKind.AGREED_TASK, utility=utility, target_id=agreed_target_id(entry.agreement_id), target_pos=place,
                         metadata={"obj_kind": ObjectiveKind.REACH_LOCATION})


def agreed_task_outcome(hero: "EntityState", state: "AuthoritativeState", objective: "ObjectiveState") -> Optional[Tuple[ObjectiveStatus, ProjectStatus]]:
    """None while the helper holds the entry the objective stands for, else RESOLVED / COMPLETED (the phase that removed it counted why)."""
    if any(agreed_target_id(agreement_id) == objective.target for agreement_id in hero.strategic.agreed_tasks):
        return None
    return ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED
