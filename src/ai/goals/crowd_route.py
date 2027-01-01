"""The strategic end of a project whose body leaves a crowded place for another (``wait_or_go.leaves_crowd``).

Called by the give-up consume step (``blocker_lifecycle.consume_giveup_records``). Pure reads: nothing here writes state; the caller carries the returned `StrategicUpdate` through the authoritative apply path.
"""
from __future__ import annotations

from typing import Optional

from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import ProjectEnd, ProjectStatus, end_record
from src.core.updates import StrategicUpdate
from src.engine.wait_or_go import leaves_crowd


def crowded_out_update(entity: EntityState, staged: StrategicUpdate, state: AuthoritativeState, tick: int) -> Optional[StrategicUpdate]:
    """The end of the current project of a body that leaves a crowded place for another: ABANDONED, typed `CROWDED_OUT`, with the current project and objective cleared, so the ordinary choice takes the next
    place; a running step is never re-aimed. It raises neither ``project_giveups`` nor a failure count: waiting is not failure. None while the body waits, or when the project is not live."""
    project_id = staged.current_project_id_set if staged.current_project_id_set is not None else entity.strategic.current_project_id
    project = next((p for p in reversed(staged.projects_add_or_update) if p.id == project_id), None) or entity.strategic.projects.get(project_id or "")
    if project is None or project.status != ProjectStatus.ACTIVE or project.ended_by is not None or not leaves_crowd(state, entity, project):
        return None
    return StrategicUpdate(
        projects_add_or_update=[end_record(project, ProjectStatus.ABANDONED, ProjectEnd.CROWDED_OUT, tick)],
        current_project_id_set="",
        current_objective_id_set="",
    )
