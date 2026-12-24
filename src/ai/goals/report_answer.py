"""Whether a reported answer's objective has ended. It sits above the engine, which holds the judgement (``reported_dangers``), so the strategic pass in ``src.systems`` can ask."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Tuple

from src.core.danger_report_objective import report_target_id
from src.core.strategic import ObjectiveStatus, ProjectStatus
from src.engine.danger_reports import reported_dangers

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState


def report_outcome(entity: "EntityState", state: "AuthoritativeState", objective: "ObjectiveState") -> Optional[Tuple[ObjectiveStatus, ProjectStatus]]:
    """FAILED / ABANDONED once the report the objective stands for is gone (the phase recorded why) or the subject would no longer answer it, else None."""
    if any(report_target_id(a.report) == objective.target for a in reported_dangers(entity, state)):
        return None
    return ObjectiveStatus.FAILED, ProjectStatus.ABANDONED
