"""Resting in place never walks: which step the current project is at, and ending the walk a body resting where it stands was already on
(TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS; docs/mechanics/04_strategic_cognition.md)."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Optional

from src.core.reflex_id import ReflexId
from src.core.strategic import (
    ObjectiveState,
    ObjectiveStatus,
    ProjectStatus,
    is_rest_here,
)
from src.core.updates import EntityUpdate, NavigationUpdate, StrategicUpdate, TaskUpdate

if TYPE_CHECKING:
    from src.core.state import EntityState


def staged_current_step(entity: "EntityState", strat_up: StrategicUpdate, current_project_id: Optional[str]) -> Optional[ObjectiveState]:
    """The active objective of the current project as staged this tick, or None when that project or objective is not active."""
    project = next((p for p in strat_up.projects_add_or_update if p.id == current_project_id), None) or entity.strategic.projects.get(current_project_id or "")
    if project is None or project.status != ProjectStatus.ACTIVE:
        return None
    obj_id = strat_up.current_objective_id_set if strat_up.current_objective_id_set is not None else project.active_objective_id
    return next((o for o in project.objectives if o.id == obj_id and o.status == ObjectiveStatus.ACTIVE), None)


def _held_move(entity: "EntityState") -> bool:
    return entity.task.work_kind == "ENTITY_MOVE"


def walk_left_over(entity: "EntityState", objective: Optional[ObjectiveState], ent_upd: Optional[EntityUpdate]) -> bool:
    """True when a body resting in place still carries a walk from before. With no held move that is its stored navigation target; the one held move that carries an older goal is ``KEEP_WALKING``. Every other held
    move is a tactical decision and ends by its own rule. A task decided this tick wins, with the target that comes with it."""
    if not is_rest_here(objective) or (ent_upd is not None and ent_upd.task is not None):
        return False
    if _held_move(entity):
        return entity.task.payload.get("reason") == ReflexId.KEEP_WALKING.value
    return entity.navigation.target is not None and not (ent_upd is not None and ent_upd.navigation and ent_upd.navigation.target_set is not None)


def end_walk(entity: "EntityState", ent_upd: EntityUpdate) -> EntityUpdate:
    """``ent_upd`` ending the body's walk: the stored target cleared, the re-emitted one dropped, and a held move (which would write it again) made idle."""
    navigation = replace(ent_upd.navigation or NavigationUpdate(), target_clear=True, target_set=None, target_purpose_set=None, target_gated_set=None)
    task = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={}) if _held_move(entity) else ent_upd.task
    return replace(ent_upd, navigation=navigation, task=task)
