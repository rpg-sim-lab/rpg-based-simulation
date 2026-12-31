"""What the strategic pass knows about a body at work (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; docs/mechanics/04_strategic_cognition.md)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.core.arrival import has_arrived
from src.core.busy import ask_stop
from src.core.strategic import ObjectiveState, is_rest_here
from src.core.updates import StrategicUpdate
from src.strategy.resting_in_place import staged_current_step

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import EntityUpdate, StateUpdate


def _step_of(project_id: Optional[str], step: Optional[ObjectiveState]) -> tuple:
    return (project_id or "", None) if step is None else (project_id, (step.id, step.target_position, step.target_entity_id))


def _place_of(state: "AuthoritativeState", step: ObjectiveState) -> Optional[tuple]:
    """Where the step is done: the creature it names as it stands now, else its point. None: it names no place, or it is a rest where the body stands."""
    if is_rest_here(step):
        return None
    if step.target_entity_id is not None:
        creature = state.entities.get(step.target_entity_id)
        return None if creature is None else creature.navigation.position
    return step.target_position


def stop_work_for_a_new_plan(state: "AuthoritativeState", entity: "EntityState", ent_upd: "EntityUpdate", strat_up: StrategicUpdate,
                             current_project_id: Optional[str]) -> "EntityUpdate":
    """``ent_upd`` asking the body's action to stop when this pass changed its current project or step and the new step is not done where it stands. No new plan, or a new
    one for this very place, leaves the work going on."""
    before = staged_current_step(entity, StrategicUpdate(), entity.strategic.current_project_id)
    after = staged_current_step(entity, strat_up, current_project_id)
    if after is None or _step_of(current_project_id, after) == _step_of(entity.strategic.current_project_id, before):
        return ent_upd
    place = _place_of(state, after)
    if place is None or has_arrived(entity.navigation.position, place):
        return ent_upd
    return ask_stop(entity, ent_upd)


def ended_this_tick(update: "StateUpdate") -> frozenset[int]:
    """The bodies whose action ends or is stopped by this tick's update: each weighs its plan now, so that its next choice is made under the plan of now."""
    return frozenset(e_id for e_id, upd in update.entity_updates.items() if upd.action is not None and upd.action.clear)
