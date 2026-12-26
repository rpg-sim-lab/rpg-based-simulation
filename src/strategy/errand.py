"""The errand step: walk to a place the body knows, do one act there, end with a typed result, then leave that place alone for a while.

An errand is a project whose active objective has ``errand_act`` set; its ``target`` is the known place's id (never a bare number, which would harvest a node or run a door act) and
``target_position`` the remembered position. The walk is the ordinary objective step. This module holds the ends and the rest; it names no goal kind and bids nothing.
Reads only: it returns records, and the strategic pass carries them through the apply path."""
from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Callable, Mapping, Optional

from src.content.errand_settings import errand_settings
from src.core.arrival import has_arrived
from src.core.cognition import known_place
from src.core.navigation_purpose import objective_walk_purpose
from src.core.strategic import (
    ErrandAct,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    end_record,
)
from src.strategy.destination_suppression import propose_target

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

ActFn = Callable[["AuthoritativeState", "EntityState", ProjectState, ObjectiveState], Optional[ProjectEnd]]

# The ends after which the place rests. A superseded, suspended or dead body's record does not rest it: the body did not finish with the place.
# WAY_CLOSED is absent: the navigation records that close a way are its memory, with their own review time.
_RESTING_ENDS = frozenset({ProjectEnd.ARRIVED, ProjectEnd.REFUSED, ProjectEnd.PLACE_GONE, ProjectEnd.DESTINATION_GIVEN_UP, ProjectEnd.REJECTED_OUT})


def _look(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState) -> Optional[ProjectEnd]:
    """Done once the body has stood still for ``look_ticks`` (a body that never stepped counts as still). It never refuses."""
    moved = body.navigation.last_moved_tick
    return ProjectEnd.ARRIVED if moved is None or state.tick - moved >= errand_settings().look_ticks else None


#: Act id -> what the act answers at the place: ARRIVED (done), REFUSED, or None (not yet).
ERRAND_ACTS: Mapping[str, ActFn] = MappingProxyType({ErrandAct.LOOK.value: _look})


def errand_objective(project: ProjectState) -> Optional[ObjectiveState]:
    """The project's active errand objective, or None when it is on no errand."""
    return next((o for o in project.objectives if o.id == project.active_objective_id and o.errand_act is not None), None)


def errand_end(state: "AuthoritativeState", body: "EntityState", project: ProjectState) -> Optional[ProjectEnd]:
    """How the errand ends now, or None: the place forgotten, then the way closed (on the way only), then, once there, the act's answer."""
    objective = errand_objective(project)
    if objective is None or objective.target is None or objective.target_position is None or objective.errand_act is None:
        return None
    if known_place(body, objective.target) is None:
        return ProjectEnd.PLACE_GONE
    if has_arrived(body.navigation.position, objective.target_position):
        return ERRAND_ACTS[objective.errand_act](state, body, project, objective)
    purpose = objective_walk_purpose(project.kind)
    return ProjectEnd.WAY_CLOSED if propose_target(body, objective.target_position, state.tick, purpose) is None else None


def errand_closed(state: "AuthoritativeState", body: "EntityState", project: ProjectState) -> Optional[ProjectState]:
    """The ended record of ``project``'s errand, or None while it goes on. A done errand completes with its objective resolved; every other end abandons it."""
    end = errand_end(state, body, project)
    if end is None:
        return None
    if end is not ProjectEnd.ARRIVED:
        return end_record(project, ProjectStatus.ABANDONED, end, state.tick)
    objectives = [replace(o, status=ObjectiveStatus.RESOLVED) if o.id == project.active_objective_id else o for o in project.objectives]
    return end_record(replace(project, objectives=objectives), ProjectStatus.COMPLETED, end, state.tick)


def resting(body: "EntityState", act: str, place_id: str, tick: int) -> bool:
    """True while an errand of ``act`` to ``place_id`` ended less than ``rest_ticks`` ago. Read from the ended project records; nothing else is stored."""
    rest = errand_settings().rest_ticks
    return any(p.ended_by in _RESTING_ENDS and p.ended_tick is not None and tick - p.ended_tick < rest
               and any(o.errand_act == act and o.target == place_id for o in p.objectives) for p in body.strategic.projects.values())
