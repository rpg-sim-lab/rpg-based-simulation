"""The errand step: walk to a place the body knows, do one act there, end with a typed result, then leave that place alone for a while. An ``ask`` walks to a body instead.

An errand is a project whose active objective has ``errand_act`` set. Its ``target`` is the known place's id (never a bare number, which would harvest a node or run a door act) and
``target_position`` the remembered position; or, for an act on the ground, ``UNEXPLORED_TARGET_ID`` and the current leg of the walk. The walk is the ordinary objective step. This module holds
the acts, the ends and the rest; it names no goal kind and bids nothing.
Reads only: it returns records, and the strategic pass carries them through the apply path."""
from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Callable, FrozenSet, Mapping, Optional, Tuple

from src.content.errand_settings import errand_settings
from src.core.arrival import has_arrived
from src.core.calendar import TICKS_PER_DAY
from src.core.cognition import known_place, known_places_of
from src.core.navigation_purpose import TargetPurpose, objective_walk_purpose
from src.core.strategic import (
    ErrandAct,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectState,
    ProjectStatus,
    body_target,
    body_target_id,
    end_record,
    lesson_transaction_id,
)
from src.strategy.destination_suppression import propose_target

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ErrandBrief

#: Whether any ground is left to walk now for this body, walk purpose, held leg and searched classes: the engine's cell walk, handed in because this layer is below the engine.
GroundRemains = Callable[["AuthoritativeState", "EntityState", TargetPurpose, Tuple[float, float], Tuple[str, ...]], bool]
#: ``(state, body, project, objective)``: whether the way this errand goes about has something to do at its place now (the engine's row for the project kind and act).
Offer = Callable[["AuthoritativeState", "EntityState", ProjectState, ObjectiveState], bool]
#: ``(state, asker, teller_id)``: whether the asker perceives that body now and can ask it.
CanAsk = Callable[["AuthoritativeState", "EntityState", int], bool]
#: ``(state, asker, teller_id, brief)``: whether the asker stands by that body, can ask it, and it has no place for the brief to tell.
NothingToTell = Callable[["AuthoritativeState", "EntityState", int, "ErrandBrief"], bool]
#: ``(state, student, teacher_id)``: whether the student stands by that teacher and could be taught by someone.
StandsByTeacher = Callable[["AuthoritativeState", "EntityState", int], bool]
#: ``(body)``: a yes-or-no read of the body's own gear or bag.
BodyRead = Callable[["EntityState"], bool]


@dataclass(frozen=True)
class ErrandWorld:
    """The engine reads an errand may need, handed in because this layer is below the engine. An act that needs a read it was not given raises."""
    ground_remains: GroundRemains
    can_ask: CanAsk
    nothing_to_tell: NothingToTell
    offer: Optional[Offer] = None
    stands_by_teacher: Optional[StandsByTeacher] = None
    needs_mending: Optional[BodyRead] = None
    carries_kit: Optional[BodyRead] = None


ActFn = Callable[["AuthoritativeState", "EntityState", ProjectState, ObjectiveState, Optional[ErrandWorld]], Optional[ProjectEnd]]
PresentFn = Callable[["AuthoritativeState", "EntityState", ProjectState, ObjectiveState, Optional[ErrandWorld]], bool]


@dataclass(frozen=True)
class ErrandActSpec:
    """What one act answers. ``present``: there is still something to walk to. ``on_the_way``: asked every time, arrived or not. ``at_place``: asked once arrived. Each end answer is
    ARRIVED (done), another end, or None (not yet).

    ``moving``: the position changes under one target id, so the errand has no one way that can close. Such an act never ends ``WAY_CLOSED``, so its ``on_the_way`` must bound it itself.
    ``marks_cells``: walking it sweeps the ground it passes.
    ``rests_the_act``: an errand of this act that ended in one of these rests the act whatever its target, not only that target. A refused ask rests every ask, whatever was asked for (a later act
    could key it on the brief's classes)."""
    present: PresentFn
    at_place: ActFn
    on_the_way: ActFn
    moving: bool = False
    marks_cells: bool = False
    rests_the_act: FrozenSet[ProjectEnd] = frozenset()


# The ends after which the place rests. A superseded, suspended or dead body's record does not rest it: the body did not finish with the place.
# WAY_CLOSED is absent: the navigation records that close a way are its memory, with their own review time.
_RESTING_ENDS = frozenset({ProjectEnd.ARRIVED, ProjectEnd.REFUSED, ProjectEnd.PLACE_GONE, ProjectEnd.DESTINATION_GIVEN_UP, ProjectEnd.REJECTED_OUT, ProjectEnd.TIME_SPENT})


def _not_yet(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    return None


def _place_known(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> bool:
    return objective.target is not None and known_place(body, objective.target) is not None


def _look(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once the body has stood still for ``look_ticks`` (a body that never stepped counts as still). It never refuses."""
    moved = body.navigation.last_moved_tick
    return ProjectEnd.ARRIVED if moved is None or state.tick - moved >= errand_settings().look_ticks else None


def _ground_left(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> bool:
    if world is None or objective.target_position is None or objective.errand_search is None:
        raise ValueError(f"project {project.id}: a ground errand needs a leg, a brief and the cell walk to say whether ground remains")
    return world.ground_remains(state, body, objective_walk_purpose(project.kind), objective.target_position, objective.errand_search.classes)


def _explore(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once the body knows a place of the brief's classes that it did not know when it set out; else spent at ``until_tick``. A search with no brief has no bound: an error."""
    brief = objective.errand_search
    if brief is None:
        raise ValueError(f"project {project.id}: a search objective with no brief")
    if learned_since(body, brief):
        return ProjectEnd.ARRIVED
    return ProjectEnd.TIME_SPENT if state.tick >= brief.until_tick else None


def learned_since(body: "EntityState", brief: "ErrandBrief") -> bool:
    """True once the body knows a place of the brief's classes that it did not know when it set out."""
    return any(p.place_id not in brief.known_before for place_class in brief.classes for p in known_places_of(body, place_class))


def found_gone(body: "EntityState") -> FrozenSet[str]:
    """The targets of ``body``'s errands that ended ``PLACE_GONE``, read from the ended records it holds: a gone place is not taken again on another's word."""
    return frozenset(o.target for p in body.strategic.projects.values() if p.ended_by == ProjectEnd.PLACE_GONE
                     for o in p.objectives if o.errand_act is not None and o.target is not None)


def _teller_here(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> bool:
    if world is None or objective.target is None:
        raise ValueError(f"project {project.id}: an errand to a body needs the engine's reads to say whether it can be asked")
    return world.can_ask(state, body, body_target_id(objective.target))


def _ask(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once a place of the brief's classes is learned; else spent at ``until_tick``; else refused when the body it stands by has none to tell. No timer and no counter."""
    brief = objective.errand_search
    if brief is None:
        raise ValueError(f"project {project.id}: an ask objective with no brief")
    if learned_since(body, brief):
        return ProjectEnd.ARRIVED
    if state.tick >= brief.until_tick:
        return ProjectEnd.TIME_SPENT
    if world is None or objective.target is None:
        raise ValueError(f"project {project.id}: an ask needs the engine's reads to hear an answer")
    return ProjectEnd.REFUSED if world.nothing_to_tell(state, body, body_target_id(objective.target), brief) else None


def buy_transaction_id(body_id: int, project_id: str) -> str:
    """The id of this errand's one purchase: an accepted transfer leaves it in ``processed_transaction_ids``, so it is the proof the buy happened."""
    return f"errand_buy:{body_id}:{project_id}"


def _bought(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once this errand's purchase was accepted. A task's outcome is not proof: it is written before the transfer is judged."""
    return ProjectEnd.ARRIVED if buy_transaction_id(body.id, project.id) in state.processed_transaction_ids else None


def _taught(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once a lesson was accepted on any day from the errand's set-out to now (the pass may run after midnight); else spent at ``until_tick``. A record with no brief has no bound, so it is spent."""
    for day in range(project.created_tick // TICKS_PER_DAY, state.tick // TICKS_PER_DAY + 1):
        if lesson_transaction_id(body.id, day * TICKS_PER_DAY) in state.processed_transaction_ids:
            return ProjectEnd.ARRIVED
    brief = objective.errand_search
    return ProjectEnd.TIME_SPENT if brief is None or state.tick >= brief.until_tick else None


def _offered(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """At the place: go on while the way has something to do (the objective step issues it), else refused. The act issues nothing."""
    if world is None or world.offer is None:
        raise ValueError(f"project {project.id}: this errand needs the engine's offer to say whether there is something to do")
    return None if world.offer(state, body, project, objective) else ProjectEnd.REFUSED


def _taught_here(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Where the teacher was last recorded: refused only when the student stands by it and there is no lesson. A teacher that has moved on, or a student that cannot ask now, is
    not a refusal: the errand goes on to its ``until_tick``."""
    if world is None or world.stands_by_teacher is None or objective.target is None:
        raise ValueError(f"project {project.id}: a lesson needs the engine's reads to say whether the student stands by the teacher")
    if _offered(state, body, project, objective, world) is None:
        return None
    return ProjectEnd.REFUSED if world.stands_by_teacher(state, body, body_target_id(objective.target)) else None


def _smith_or_kit(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> bool:
    """A repair's place: a known smith, or the body itself while it carries a kit."""
    if objective.target != body_target(body.id):
        return _place_known(state, body, project, objective, world)
    if world is None or world.carries_kit is None:
        raise ValueError(f"project {project.id}: a repair with a kit needs the engine's read of the bag")
    return world.carries_kit(body)


def _mended(state: "AuthoritativeState", body: "EntityState", project: ProjectState, objective: ObjectiveState, world: Optional[ErrandWorld]) -> Optional[ProjectEnd]:
    """Done once no worn piece is at the mending line or under it."""
    if world is None or world.needs_mending is None:
        raise ValueError(f"project {project.id}: a repair needs the engine's read of the worn gear")
    return None if world.needs_mending(body) else ProjectEnd.ARRIVED


#: Act id -> its spec. A new act is a new ``ErrandAct`` value and its row here.
ERRAND_ACTS: Mapping[str, ErrandActSpec] = MappingProxyType({
    ErrandAct.LOOK.value: ErrandActSpec(present=_place_known, at_place=_look, on_the_way=_not_yet),
    ErrandAct.EXPLORE.value: ErrandActSpec(present=_ground_left, at_place=_not_yet, on_the_way=_explore, moving=True, marks_cells=True),
    ErrandAct.ASK.value: ErrandActSpec(present=_teller_here, at_place=_not_yet, on_the_way=_ask, moving=True, rests_the_act=frozenset({ProjectEnd.REFUSED})),
    ErrandAct.BUY.value: ErrandActSpec(present=_place_known, at_place=_offered, on_the_way=_bought),
    ErrandAct.LESSON.value: ErrandActSpec(present=_teller_here, at_place=_taught_here, on_the_way=_taught, moving=True,
                                          rests_the_act=frozenset({ProjectEnd.REFUSED, ProjectEnd.ARRIVED})),
    ErrandAct.MEND.value: ErrandActSpec(present=_smith_or_kit, at_place=_offered, on_the_way=_mended),
})


def errand_objective(project: ProjectState) -> Optional[ObjectiveState]:
    """The project's active errand objective, or None when it is on no errand."""
    return next((o for o in project.objectives if o.id == project.active_objective_id and o.errand_act is not None), None)


def current_errand(body: "EntityState") -> Optional[ObjectiveState]:
    """The errand objective of the body's CURRENT, ACTIVE project, else None."""
    strategic = body.strategic
    current = strategic.projects.get(strategic.current_project_id) if strategic.current_project_id else None
    if current is None or current.status != ProjectStatus.ACTIVE:
        return None
    return errand_objective(current)


def walking_errand(body: "EntityState") -> Optional[ObjectiveState]:
    """``current_errand`` when its act sweeps the ground it passes, else None."""
    objective = current_errand(body)
    return objective if objective is not None and objective.errand_act is not None and ERRAND_ACTS[objective.errand_act].marks_cells else None


def errand_end(state: "AuthoritativeState", body: "EntityState", project: ProjectState, world: Optional[ErrandWorld] = None) -> Optional[ProjectEnd]:
    """How the errand ends now, or None: the act's answer on the way (so what was found on the last cell counts), then nothing left to walk to, then, once there, its answer at the place, else
    the way closed (never for a moving act)."""
    objective = errand_objective(project)
    if objective is None or objective.target is None or objective.target_position is None or objective.errand_act is None:
        return None
    spec = ERRAND_ACTS[objective.errand_act]
    answer = spec.on_the_way(state, body, project, objective, world)
    if answer is not None:
        return answer
    if not spec.present(state, body, project, objective, world):
        return ProjectEnd.PLACE_GONE
    if has_arrived(body.navigation.position, objective.target_position):
        return spec.at_place(state, body, project, objective, world)
    if spec.moving:
        return None
    purpose = objective_walk_purpose(project.kind)
    return ProjectEnd.WAY_CLOSED if propose_target(body, objective.target_position, state.tick, purpose) is None else None


def errand_closed(state: "AuthoritativeState", body: "EntityState", project: ProjectState, world: Optional[ErrandWorld] = None) -> Optional[ProjectState]:
    """The ended record of ``project``'s errand, or None while it goes on. A done errand completes with its objective resolved; every other end abandons it."""
    end = errand_end(state, body, project, world)
    if end is None:
        return None
    if end is not ProjectEnd.ARRIVED:
        return end_record(project, ProjectStatus.ABANDONED, end, state.tick)
    objectives = [replace(o, status=ObjectiveStatus.RESOLVED) if o.id == project.active_objective_id else o for o in project.objectives]
    return end_record(replace(project, objectives=objectives), ProjectStatus.COMPLETED, end, state.tick)


def resting(body: "EntityState", kind: str, act: str, place_id: str, tick: int) -> bool:
    """True while an errand of a ``kind`` project, of ``act`` to ``place_id``, ended less than ``rest_ticks`` ago; for an end in the act's ``rests_the_act``, also while one that ended so did,
    whatever its target. Read from the ended project records; nothing else is stored."""
    rest = errand_settings().rest_ticks
    spec = ERRAND_ACTS.get(act)
    any_target: FrozenSet[ProjectEnd] = frozenset() if spec is None else spec.rests_the_act
    return any(p.kind == kind and p.ended_by in _RESTING_ENDS and p.ended_tick is not None and tick - p.ended_tick < rest
               and any(o.errand_act == act and (o.target == place_id or p.ended_by in any_target) for o in p.objectives) for p in body.strategic.projects.values())
