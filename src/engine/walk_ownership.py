"""A walk ends with the goal it belongs to (TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO).

One pipeline step before swaps and movement routing: a stored walk whose purpose names a project kind is cleared, and so not walked, when the body holds
neither an active or suspended project of that kind nor a held intent. No movement mode, goal, species or action is named. A walk with no project
("none", or no purpose) is left alone; group walks have no owner yet (the ticket's open item).
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from typing import TYPE_CHECKING

from src.core.navigation_purpose import walk_is_orphaned
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate


@dataclass(frozen=True, slots=True)
class WalkEndedWithItsGoal(EntityUpdate):
    """The typed end of a held ``ENTITY_MOVE`` whose walk has no owner left: target cleared, idle ``ENTITY_ACT``. Its own type, so it is not counted as a suppression."""


def _holds_intent(entity: "EntityState", staged: EntityUpdate) -> bool:
    task = staged.task
    if task is not None and task.held_intent_set is not None:
        return True
    return entity.task.held_intent is not None and not (task is not None and task.held_intent_clear)


def _without_walk(entity: "EntityState", upd: EntityUpdate) -> EntityUpdate:
    nav = replace(upd.navigation or NavigationUpdate(), target_set=None, target_purpose_set=None, target_gated_set=None, target_clear=True)
    upd = replace(upd, navigation=nav)
    task = upd.task or TaskUpdate()
    if entity.task.work_kind != "ENTITY_MOVE" or task.work_kind_set not in (None, "ENTITY_MOVE") or type(upd) is not EntityUpdate:
        return upd
    upd = replace(upd, task=replace(task, work_kind_set="ENTITY_ACT", payload_set={}))
    return WalkEndedWithItsGoal(**{f.name: getattr(upd, f.name) for f in fields(upd)})


def clear_orphaned_walks(state: "AuthoritativeState", update: "StateUpdate") -> "StateUpdate":
    """Clear every orphaned walk, with a same-tick re-emission of it. A body whose update stages a new walk is left alone: another tile, or a purpose
    other than the stored one (a re-emission carries the stored purpose unchanged)."""
    ended = {}
    for eid, entity in state.entities.items():
        if not walk_is_orphaned(entity):
            continue
        staged = update.entity_updates.get(eid) or EntityUpdate(entity_id=eid)
        nav = staged.navigation
        new_walk = nav is not None and nav.target_set is not None and (
            tuple(nav.target_set) != entity.navigation.target or nav.target_purpose_set not in (None, entity.navigation.target_purpose))
        if new_walk or _holds_intent(entity, staged):
            continue
        ended[eid] = _without_walk(entity, staged)
    return replace(update, entity_updates={**update.entity_updates, **ended}) if ended else update
