"""The errand step: walk to a place the body knows, do one act there, end with a typed result, then leave that place alone for a while.

An errand is a project whose active objective has ``errand_act`` set. Its ``target`` is the known place's id (never a bare number, which would harvest a node or run a door act) and
``target_position`` the remembered position; or, for an act on the ground, ``UNEXPLORED_TARGET_ID`` and the current leg of the walk. The walk is the ordinary objective step. This module holds
the acts, the ends and the rest; it names no goal kind and bids nothing.
Reads only: it returns records, and the strategic pass carries them through the apply path."""
from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Callable, Mapping, Optional, Tuple

from src.content.errand_settings import errand_settings
from src.core.arrival import has_arrived
from src.core.cognition import known_place, known_places_of
from src.core.navigation_purpose import TargetPurpose, objective_walk_purpose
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
#: Whether any ground is left to walk now for this body, walk purpose, held leg and searched classes: the engine's cell walk, handed in because this layer is below the engine.
GroundRemains = Callable[["AuthoritativeState", "EntityState", TargetPurpose, Tuple[float, float], Tuple[str, ...]], bool]
PresentFn = Callable[["AuthoritativeState", "EntityState", ProjectState, ObjectiveState, Optional[GroundRemains]], bool]


@dataclass(frozen=True)
class ErrandActSpec:
    """What one act answers. ``present``: there is still something to walk to. ``on_the_way``: asked every time, arrived or not. ``at_place``: asked once arrived. Each end answer is
    ARRIVED (done), another end, or None (not yet).

    ``moving``: the position changes under one target id, so the errand has no one way that can close. Such an act never ends ``WAY_CLOSED``, so its ``on_the_way`` must bound it itself.
    ``marks_cells``: walking it sweeps the ground it passes."""
    present: PresentFn
    at_place: ActFn
    on_the_way: ActFn
    moving: bool = False
    marks_cells: bool = False


# The ends after which the place rests. A superseded, suspended or dead body's record does not rest it: the body did not finish with the place.
# WAY_CLOSED is absent: the navigation records that close a way are its memory, with their own review time.
_RESTING_ENDS = frozenset({ProjectEnd.ARRIVED, ProjectEnd.REFUSED, ProjectEnd.PLACE_GONE, ProjectEnd.DESTINATION_GIVEN_UP, ProjectEnd.REJECTED_OUT, ProjectEnd.TIME_SPENT})


def _not_yet(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState) -> Optional[ProjectEnd]:
    return None


def _place_known(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, ground: Optional[GroundRemains]) -> bool:
    return objective.target is not None and known_place(body, objective.target) is not None


def _look(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState) -> Optional[ProjectEnd]:
    """Done once the body has stood still for ``look_ticks`` (a body that never stepped counts as still). It never refuses."""
    moved = body.navigation.last_moved_tick
    return ProjectEnd.ARRIVED if moved is None or state.tick - moved >= errand_settings().look_ticks else None


def _ground_left(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, ground: Optional[GroundRemains]) -> bool:
    if ground is None or objective.target_position is None or objective.errand_search is None:
        raise ValueError(f"project {project.id}: a ground errand needs a leg, a brief and the cell walk to say whether ground remains")
    return ground(state, body, objective_walk_purpose(project.kind), objective.target_position, objective.errand_search.classes)


def _explore(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState) -> Optional[ProjectEnd]:
    """Done once the body knows a place of the brief's classes that it did not know when it set out; else spent at ``until_tick``. A search with no brief has no bound: an error."""
    brief = objective.errand_search
    if brief is None:
        raise ValueError(f"project {project.id}: a search objective with no brief")
    if any(p.place_id not in brief.known_before for place_class in brief.classes for p in known_places_of(body, place_class)):
        return ProjectEnd.ARRIVED
    return ProjectEnd.TIME_SPENT if state.tick >= brief.until_tick else None


#: Act id -> its spec. A new act is a new ``ErrandAct`` value and its row here.
ERRAND_ACTS: Mapping[str, ErrandActSpec] = MappingProxyType({
    ErrandAct.LOOK.value: ErrandActSpec(present=_place_known, at_place=_look, on_the_way=_not_yet),
    ErrandAct.EXPLORE.value: ErrandActSpec(present=_ground_left, at_place=_not_yet, on_the_way=_explore, moving=True, marks_cells=True),
})


def errand_objective(project: ProjectState) -> Optional[ObjectiveState]:
    """The project's active errand objective, or None when it is on no errand."""
    return next((o for o in project.objectives if o.id == project.active_objective_id and o.errand_act is not None), None)


def walking_errand(body: "EntityState") -> Optional[ObjectiveState]:
    """The errand objective of the body's CURRENT, ACTIVE project when its act sweeps the ground it passes, else None."""
    strategic = body.strategic
    current = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id else None
    if current is None or current.status != ProjectStatus.ACTIVE:
        return None
    objective = errand_objective(current)
    return objective if objective is not None and objective.errand_act is not None and ERRAND_ACTS[objective.errand_act].marks_cells else None


def errand_end(state: "AuthoritativeState", body: "EntityState", project: ProjectState, ground: Optional[GroundRemains] = None) -> Optional[ProjectEnd]:
    """How the errand ends now, or None: the act's answer on the way (so what was found on the last cell counts), then nothing left to walk to, then, once there, its answer at the place, else
    the way closed (never for a moving act)."""
    objective = errand_objective(project)
    if objective is None or objective.target is None or objective.target_position is None or objective.errand_act is None:
        return None
    spec = ERRAND_ACTS[objective.errand_act]
    answer = spec.on_the_way(state, body, project, objective)
    if answer is not None:
        return answer
    if not spec.present(state, body, project, objective, ground):
        return ProjectEnd.PLACE_GONE
    if has_arrived(body.navigation.position, objective.target_position):
        return spec.at_place(state, body, project, objective)
    if spec.moving:
        return None
    purpose = objective_walk_purpose(project.kind)
    return ProjectEnd.WAY_CLOSED if propose_target(body, objective.target_position, state.tick, purpose) is None else None


def errand_closed(state: "AuthoritativeState", body: "EntityState", project: ProjectState, ground: Optional[GroundRemains] = None) -> Optional[ProjectState]:
    """The ended record of ``project``'s errand, or None while it goes on. A done errand completes with its objective resolved; every other end abandons it."""
    end = errand_end(state, body, project, ground)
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
