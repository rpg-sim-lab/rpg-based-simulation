"""The keeper of a helper's agreed tasks (``StrategicComponent.agreed_tasks``): who can be told, what the asker's task is now, and when an entry ends.

``AgreedTaskPhase`` is the one writer of updates and removals; ``CooperationPhase`` only takes a task on. The other functions are pure reads. An entry ends for one of five named
causes, each counted in ``StateUpdate.metric_counters`` as ``agreed_task_end_<cause>``: ``helper_dead``, ``until``, ``asker_dead_seen``, ``arrived`` and ``task_over``."""
from __future__ import annotations

from dataclasses import replace
from functools import partial
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from src.core.arrival import has_arrived
from src.core.ask_memory import task_key
from src.core.calendar import is_night
from src.core.strategic import (
    CONGESTION_BLOCKER_ID,
    ContractStatus,
    ContractTask,
    is_live_project,
    is_rest_here,
)
from src.core.updates import EntityUpdate, StrategicUpdate
from src.domains.cooperation.providers import AskingView
from src.engine.body_verdicts import perceives
from src.engine.sleep_debt import is_asleep
from src.engine.tactical import TacticalDecisionSystem

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import AgreedTask, ObjectiveState, ProjectState
    from src.core.updates import StateUpdate


def can_be_told(state: "AuthoritativeState", asker: "EntityState", other: "EntityState") -> bool:
    """True when ``other`` can be told, or told again, by ``asker``: both active, alive and awake, and ``other`` perceives ``asker``. No trust and no range of its own."""
    for body in (asker, other):
        if not (body.lifecycle.active and body.combat.alive) or is_asleep(body):
            return False
    return perceives(other, asker, night=is_night(state.world_time), tick=state.tick)


def objective_place(state: "AuthoritativeState", asker: "EntityState", objective: "ObjectiveState") -> Optional[Tuple[float, float]]:
    """Where ``asker`` can say its ``objective`` is, or None. A target body is named where the asker perceives it now, else where the objective recorded it."""
    if is_rest_here(objective) or objective.target == CONGESTION_BLOCKER_ID:
        return None
    if objective.target_entity_id is not None:
        body = state.entities.get(objective.target_entity_id)
        if body is not None and perceives(asker, body, night=is_night(state.world_time), tick=state.tick):
            return body.navigation.position
        return objective.target_position
    if not objective.target:
        return objective.target_position
    return TacticalDecisionSystem._resolve_target_position(state, objective)[0]


def asking_view(state: "AuthoritativeState") -> AskingView:
    """``state`` with the two answers ``CooperationPhase`` asks about it."""
    return AskingView(state, partial(can_be_told, state), partial(objective_place, state))


def _objective_for_task(project: "ProjectState", wanted: Tuple[str, str]) -> Optional["ObjectiveState"]:
    """The active objective of a live ``project`` when it is the task ``wanted``, else None."""
    if not is_live_project(project):
        return None
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if objective is None or task_key(ContractTask(kind=objective.kind.value, target=objective.target or "")) != wanted:
        return None
    return objective


def task_as_told(state: "AuthoritativeState", asker: "EntityState", told: ContractTask) -> Optional[ContractTask]:
    """The task ``asker`` would tell now: None when no live project of its own still holds it; with the present place when its current project holds it and gives one;
    else ``told`` unchanged."""
    wanted = task_key(told)
    projects = asker.strategic.projects
    current = projects.get(asker.strategic.current_project_id or "")
    objective = None if current is None else _objective_for_task(current, wanted)
    if objective is not None:
        place = objective_place(state, asker, objective)
        return told if place is None else replace(told, place=place)
    return told if any(_objective_for_task(p, wanted) is not None for p in projects.values()) else None


def _end_or_retell(state: "AuthoritativeState", helper: "EntityState", entry: "AgreedTask") -> Tuple[Optional[str], Optional[ContractTask]]:
    """(why ``entry`` ends, the task it is to be written again with); at most one of the two is set. The first matching rule wins."""
    if not (helper.lifecycle.active and helper.combat.alive):
        return "helper_dead", None
    if state.tick >= entry.until_tick:
        return "until", None
    asker = state.entities.get(entry.asker_id)
    awake = not is_asleep(helper)
    if (asker is not None and not asker.combat.alive and awake
            and perceives(helper, asker, night=is_night(state.world_time), tick=state.tick, include_dead=True)):
        return "asker_dead_seen", None
    if awake and entry.task.place is not None and has_arrived(helper.navigation.position, entry.task.place):
        return "arrived", None
    if asker is None or not can_be_told(state, asker, helper):
        return None, None
    agreement = asker.strategic.contracts.get(entry.agreement_id)
    if agreement is None or agreement.status != ContractStatus.ACTIVE:
        return "task_over", None
    told = task_as_told(state, asker, entry.task)
    if told is None:
        return "task_over", None
    return None, told if told.place != entry.task.place else None


class AgreedTaskPhase:
    """Ends or re-tells every agreed task, every tick, after the tick's combat. It reads ``state`` only: an entry staged this tick is handled the next."""

    @staticmethod
    def apply(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
        """``update`` with the ended entries removed and the moved places written; ``update`` itself when nothing changes."""
        new_updates = dict(update.entity_updates)
        ends: Dict[str, int] = {}
        changed = False
        for helper_id in sorted(state.entities):
            helper = state.entities[helper_id]
            retold: Dict[str, "AgreedTask"] = {}
            ended: List[str] = []
            for agreement_id, entry in sorted(helper.strategic.agreed_tasks.items()):
                cause, task = _end_or_retell(state, helper, entry)
                if cause is not None:
                    ended.append(agreement_id)
                    ends[cause] = ends.get(cause, 0) + 1
                elif task is not None:
                    retold[agreement_id] = replace(entry, task=task)
            if not retold and not ended:
                continue
            staged = StrategicUpdate(agreed_tasks_add=retold, agreed_tasks_remove=tuple(ended))
            new_updates[helper_id] = new_updates.get(helper_id, EntityUpdate(entity_id=helper_id)).merge(
                EntityUpdate(entity_id=helper_id, strategic=staged))
            changed = True
        if not changed:
            return update
        counters = dict(update.metric_counters)
        for cause, count in ends.items():
            counters[f"agreed_task_end_{cause}"] = counters.get(f"agreed_task_end_{cause}", 0) + count
        return replace(update, entity_updates=new_updates, metric_counters=counters)
