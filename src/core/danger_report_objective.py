"""The reads of a heard or reported answer that need no judgement, in the lowest layer so that systems, ai and engine share one definition of each.

The judgement (would the subject still answer the report) stays in ``src.engine.danger_reports``."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.core.strategic import GoalKind, ObjectiveKind

if TYPE_CHECKING:
    from src.core.cognition import DangerReport
    from src.core.state import EntityState
    from src.core.strategic import ObjectiveState, ProjectState

_REPORT_TARGET = "danger:"


def report_target_id(report: "DangerReport") -> str:
    """The objective target that stands for ``report``, built only from fields that never change, so an in-place upgrade does not orphan it. Matched by comparing, never parsed."""
    return f"{_REPORT_TARGET}{report.kind.value}:{report.affected_id}:{report.first_tick}"


def is_report_target(target: str) -> bool:
    """True when ``target`` stands for some report, the holder's own or one it was told of. Its fields are not read."""
    return target.startswith(_REPORT_TARGET)


def is_report_objective(project: "ProjectState", objective: "ObjectiveState") -> bool:
    """True for the step of a heard or reported answer: an engage project walking to a place, naming no body."""
    return (project.kind == GoalKind.COMBAT_ENGAGE and objective.kind == ObjectiveKind.REACH_LOCATION
            and objective.target_entity_id is None and objective.target_position is not None)


def current_step(entity: "EntityState") -> Optional[Tuple["ProjectState", "ObjectiveState"]]:
    """The body's current project and the step it is on, or None."""
    project = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if project is None:
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    return None if objective is None else (project, objective)


def answering_step(entity: "EntityState") -> Optional["ObjectiveState"]:
    """The report step the body's current project is on, or None when it answers no report now."""
    step = current_step(entity)
    return step[1] if step is not None and is_report_objective(*step) else None


def has_new_report(entity: "EntityState", tick: int) -> bool:
    """True on the first tick a new report is in state, which is when the strategic pass weighs it."""
    return entity.cognition.memory.has_danger_report_from(tick - 1)
