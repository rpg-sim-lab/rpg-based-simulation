"""What the strategic pass knows about a body at work (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; docs/mechanics/04_strategic_cognition.md)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.content.actions import outlives_a_new_plan
from src.core.arrival import has_arrived
from src.core.busy import ask_stop
from src.core.danger_report_objective import is_report_objective
from src.core.strategic import ObjectiveState, is_rest_here
from src.core.updates import StrategicUpdate
from src.strategy.resting_in_place import staged_current_step

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.core.updates import EntityUpdate, StateUpdate


def _step_of(project_id: Optional[str], step: Optional[ObjectiveState]) -> tuple:
    return (project_id or "", None) if step is None else (project_id, (step.id, step.target_position, step.target_entity_id))


def _done_at_this_place(entity: "EntityState", step: ObjectiveState) -> bool:
    """Whether the work may go on under ``step``: the step is a place and the body stands there, or it names nothing. A rest, and a step for a creature, is never the work."""
    if is_rest_here(step) or step.target_entity_id is not None:
        return False
    return step.target_position is None or has_arrived(entity.navigation.position, step.target_position)


def stop_work_for_a_new_plan(entity: "EntityState", ent_upd: "EntityUpdate", strat_up: StrategicUpdate,
                             current_project_id: Optional[str]) -> "EntityUpdate":
    """``ent_upd`` asking the body's action, or its request that waits to start, to stop when this pass changed its current project or step and the new step is not done by
    working where it stands. No new plan, or a new one for this very place, leaves the work going on, and so does any new plan for a running action whose row is not
    stopped by one, unless the new step answers a danger report."""
    before = staged_current_step(entity, StrategicUpdate(), entity.strategic.current_project_id)
    after = staged_current_step(entity, strat_up, current_project_id)
    if after is None or _step_of(current_project_id, after) == _step_of(entity.strategic.current_project_id, before):
        return ent_upd
    if _done_at_this_place(entity, after):
        return ent_upd
    if _goes_on(entity, ent_upd) and not _answers_a_report(entity, strat_up, current_project_id, after):
        return ent_upd
    return ask_stop(entity, ent_upd)


def _goes_on(entity: "EntityState", ent_upd: "EntityUpdate") -> bool:
    """Whether the body's action, running or starting this tick, is one no ordinary new plan stops."""
    change = ent_upd.action
    record = entity.action if change is None else change.set_record or (None if change.clear else entity.action)
    return record is not None and outlives_a_new_plan(record.action)


def _answers_a_report(entity: "EntityState", strat_up: StrategicUpdate, project_id: Optional[str], step: ObjectiveState) -> bool:
    """Whether ``step`` of the project as staged this tick is the answer to a heard or reported danger."""
    project = next((p for p in strat_up.projects_add_or_update if p.id == project_id), None) or entity.strategic.projects.get(project_id or "")
    return project is not None and is_report_objective(project, step)


def ended_this_tick(update: "StateUpdate") -> frozenset[int]:
    """The bodies whose action ends or is stopped by this tick's update: each weighs its plan now, so that its next choice is made under the plan of now."""
    return frozenset(e_id for e_id, upd in update.entity_updates.items() if upd.action is not None and upd.action.clear)
