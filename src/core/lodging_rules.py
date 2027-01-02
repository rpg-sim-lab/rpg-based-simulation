# Compliance IDs: STRAT-295
"""The stay-or-leave rule of a lodger (F3, divergence 2.155), kept in core so the decision layers (systems) and the apply layers (engine) read one definition.

A lodger holds its bed only while it uses it: it STAYS while its task is a rest (asleep or awake), a sleep or a meal, and LEAVES when anything else (including no task) is decided."""
from __future__ import annotations

from typing import Any, Mapping, Optional, Tuple

from src.core.busy import ENDED_ACTION_KEY, eating
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ProjectState,
    ProjectStatus,
)

SLEEP_ACTIONS = frozenset({"SLEEP", "REST"})  # the actions that put a subject to sleep; each is held until the debt is below the wake line
REST_AWAKE = "REST_AWAKE"  # resting to heal: the body uses a bed or lies on its tile, but stays awake (no sleep debt is paid off, it is not a sleeper)
BED_ACTIONS = frozenset({"REST", REST_AWAKE})  # the held actions that use a bed


def is_resting_awake(task: Any) -> bool:
    """True when ``task`` is a held rest of a body that stays awake (``REST_AWAKE``)."""
    return bool(task.work_kind == "ENTITY_ACT" and task.payload.get("action") == REST_AWAKE)


def active_recover_project(projects: Mapping[str, ProjectState], current_id: Optional[str]) -> Optional[ProjectState]:
    """The ACTIVE recover project ``current_id`` names in ``projects``, or None: the project an awake rest is held for."""
    project = projects.get(current_id or "")
    return project if project is not None and project.kind == GoalKind.RECOVER and project.status == ProjectStatus.ACTIVE else None


def awake_rest_is_where_its_goal_is(entity: Any) -> bool:
    """True when the current ACTIVE recover project of ``entity`` rests where the body lies: its step rests in place, or names the body's own tile (a lodger's is its building's). False with no such
    project, and once the goal names another place: its own land came to harm it, or a bed is a way now."""
    project = active_recover_project(entity.strategic.projects, entity.strategic.current_project_id)
    if project is None:
        return False
    step = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if step is None or step.target == REST_HERE_TARGET_ID or step.target_position is None:
        return True
    return tuple(int(c) for c in step.target_position) == tuple(int(c) for c in entity.navigation.position)


def projects_after(strategic: Any, staged: Any) -> Tuple[Mapping[str, ProjectState], Optional[str]]:
    """The projects and the current project id of ``strategic`` once the update ``staged`` (or None) is applied."""
    if staged is None:
        return strategic.projects, strategic.current_project_id
    current = strategic.current_project_id if staged.current_project_id_set is None else staged.current_project_id_set
    return {**strategic.projects, **{p.id: p for p in staged.projects_add_or_update}}, current


def keeps_lodging(work_kind: Optional[str], payload: Any) -> bool:
    """True when a lodger's resulting task keeps it indoors: it is still resting or sleeping, or it is eating (only EAT was ruled, scope 7). Anything else, including no task at all
    (the held rest ended this tick), means it leaves: a lodger holds a bed only while it uses it, so the bed is free the tick its rest ends and no lodger can be stranded
    awake indoors waiting for a decision (risk R5). The brain then decides from the reach tile, where the building's services are still in reach."""
    if isinstance(payload, dict) and ENDED_ACTION_KEY in payload:
        return True  # an action just ended or stopped (a lodger's only one is a meal): the next decision says whether it goes
    action = (payload or {}).get("action") if isinstance(payload, dict) else None
    if not action:
        return False
    return action in SLEEP_ACTIONS or action in BED_ACTIONS or action == "EAT"


def is_lodged_stayer(entity: Any) -> bool:
    """True for a lodger whose held rest or meal goes on: it has no movement intent (F3, divergence 2.155). A decision pass reads this and writes no walk target for it; it never writes `lodged_in`.
    A lodger whose rest has ended is not a stayer: it decides again and leaves through `place_leavers`."""
    return entity.navigation.lodged_in is not None and (eating(entity) or keeps_lodging(entity.task.work_kind, entity.task.payload))


def is_lodged(entity: Any) -> bool:
    """True while ``entity`` lodges in a building. The one predicate every spatial index, perception and targeting filter reads."""
    return entity.navigation.lodged_in is not None


def outside_entity(entity: Any) -> Any:
    """``entity`` as seen from outside: None when it is absent or lodged (nobody outside can reach, ask or see a lodger)."""
    return None if entity is None or is_lodged(entity) else entity


def lodged_in_field(entity: Any) -> dict:
    """The read-model field of a lodger: ``{"lodged_in": building id}`` while lodged, else nothing (a subject that never lodged keeps its form)."""
    return {"lodged_in": entity.navigation.lodged_in} if is_lodged(entity) else {}
