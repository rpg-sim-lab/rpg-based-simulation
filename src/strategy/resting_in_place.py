"""Resting in place never walks: which step the current project is at, and ending the walk a body resting where it stands was already on
(TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS; docs/mechanics/04_strategic_cognition.md)."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, List, Optional

from src.content.activity_settings import sleep_numbers
from src.core.lodging_rules import SLEEP_ACTIONS, is_lodged
from src.core.strategic import (
    REST_SPOT_TARGET_ID,
    GoalKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
    is_rest_here,
)
from src.core.updates import EntityUpdate, NavigationUpdate, StrategicUpdate

if TYPE_CHECKING:
    from src.core.state import EntityState


def staged_project(entity: "EntityState", strat_up: StrategicUpdate, project_id: Optional[str]) -> Optional[ProjectState]:
    """The body's project ``project_id`` as staged this tick, or None."""
    return next((p for p in strat_up.projects_add_or_update if p.id == project_id), None) or entity.strategic.projects.get(project_id or "")


def staged_current_step(entity: "EntityState", strat_up: StrategicUpdate, current_project_id: Optional[str]) -> Optional[ObjectiveState]:
    """The active objective of the current project as staged this tick, or None when that project or objective is not active."""
    project = staged_project(entity, strat_up, current_project_id)
    if project is None or project.status != ProjectStatus.ACTIVE:
        return None
    obj_id = strat_up.current_objective_id_set if strat_up.current_objective_id_set is not None else project.active_objective_id
    return next((o for o in project.objectives if o.id == obj_id and o.status == ObjectiveStatus.ACTIVE), None)


def _sleeps(entity: "EntityState") -> bool:
    return entity.task.work_kind == "ENTITY_ACT" and entity.task.payload.get("action") in SLEEP_ACTIONS


def stays_where_it_sleeps(entity: "EntityState", objective: Optional[ObjectiveState]) -> bool:
    """True when the step is the walk to a tile to rest on and the body already sleeps or lodges: it gets no walk target (divergence 2.319)."""
    if objective is None or objective.target != REST_SPOT_TARGET_ID:
        return False
    return _sleeps(entity) or is_lodged(entity)


def is_rest_still_slept(entity: "EntityState", project: ProjectState) -> bool:
    """True for a rest of a body that is asleep: it is not set aside for too long while the body does just that. How it ends is read when the body is up (`rests_finished_up`)."""
    return project.kind == GoalKind.FATIGUE and _sleeps(entity)


def rests_finished_up(entity: "EntityState") -> List[ProjectState]:
    """The SUSPENDED rests of a body that is up with less debt than a rest starts from, each COMPLETED: it slept enough and has nothing to take up."""
    if _sleeps(entity) or entity.biological.sleep_debt >= sleep_numbers().rest_start_debt:
        return []
    return [replace(p, status=ProjectStatus.COMPLETED, suspended_since=None) for p in entity.strategic.projects.values()
            if p.kind == GoalKind.FATIGUE and p.status == ProjectStatus.SUSPENDED and p.ended_by is None]


def walk_left_over(entity: "EntityState", objective: Optional[ObjectiveState], ent_upd: Optional[EntityUpdate]) -> bool:
    """True when a body resting in place still carries a walk from before: a stored navigation target and no held move. A held move is a tactical decision and ends by its own rule. A task issued this tick
    wins, with the target that comes with it; clearing the held action issues none. The stored target sent again with no task issued is the old walk; a different target wins."""
    task = ent_upd.task if ent_upd is not None else None
    issued = task is not None and (task.work_kind_set is not None or bool(task.payload_set))
    if not is_rest_here(objective) or entity.task.work_kind == "ENTITY_MOVE" or issued:
        return False
    sent = ent_upd.navigation.target_set if ent_upd is not None and ent_upd.navigation else None
    return entity.navigation.target is not None and (sent is None or sent == entity.navigation.target)


def end_walk(ent_upd: EntityUpdate) -> EntityUpdate:
    """``ent_upd`` ending the body's walk: the stored target cleared and the re-emitted one dropped."""
    navigation = replace(ent_upd.navigation or NavigationUpdate(), target_clear=True, target_set=None, target_purpose_set=None, target_gated_set=None)
    return replace(ent_upd, navigation=navigation)
