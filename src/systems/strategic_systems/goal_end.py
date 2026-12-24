"""A goal pass that ends the current project chooses the next one in the same pass.

Without this the body holds no goal until its next goal pass, a whole cadence later. Pure: nothing here writes state. The second choice is
made on the subject as the next pass would see it (the staged update applied by the authoritative `StrategicPatch`), and its writes are
merged behind the first ones. Only `intelligence.py` imports this module.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Callable, Optional

from src.core.state import EntityState
from src.core.strategic import ProjectState, ProjectStatus, project_target_matches
from src.core.updates import StrategicUpdate
from src.engine.patches import StrategicPatch

_ENDED = (ProjectStatus.COMPLETED, ProjectStatus.ABANDONED)


def _staged_view(entity: EntityState, update: StrategicUpdate) -> EntityState:
    """``entity`` with ``update`` applied to its strategic state, by the same function the authoritative apply uses."""
    changes: dict = {}
    StrategicPatch(entity_id=entity.id, strategic=update).apply(entity, changes)
    return replace(entity, strategic=changes.get("strategic", entity.strategic))


def _ended_record(entity: EntityState, update: StrategicUpdate) -> Optional[ProjectState]:
    """The record of the current project that ``update`` ends and clears without choosing another, or None."""
    current = entity.strategic.current_project_id
    if not current or update.current_project_id_set != "":
        return None
    return next((p for p in reversed(update.projects_add_or_update) if p.id == current and p.status in _ENDED), None)


def goal_pass_view(entity: EntityState, staged: StrategicUpdate) -> EntityState:
    """The subject the goal pass reads after the earlier half of the strategic pass staged ``staged``: with its blockers overlaid, and, when
    that half ended the current project, with all of it applied."""
    if _ended_record(entity, staged) is not None:
        return _staged_view(entity, staged)
    blockers = {**entity.strategic.blockers, **{b.id: b for b in staged.blockers_add_or_update}}
    if blockers == entity.strategic.blockers:
        return entity
    return replace(entity, strategic=replace(entity.strategic, blockers=blockers))


def _repeats(ended: ProjectState, chosen: ProjectState) -> bool:
    """True when ``chosen`` would take the ended record's id, or is the same kind at the same target."""
    if chosen.id == ended.id:
        return True
    step = next((o for o in chosen.objectives if o.id == chosen.active_objective_id), None)
    target, target_entity = (step.target, step.target_entity_id) if step is not None else (None, None)
    return chosen.kind == ended.kind and project_target_matches(ended, target, target_entity)


def choose_after_end(entity: EntityState, first: StrategicUpdate, evaluate: Callable[[EntityState], StrategicUpdate]) -> StrategicUpdate:
    """``first``, followed by the choice ``evaluate`` makes on the subject without its just-ended project. ``first`` alone when it ended
    nothing, or when that choice would repeat what just ended (the subject then waits for its next pass, so a goal cannot end and return at once)."""
    ended = _ended_record(entity, first)
    if ended is None:
        return first
    view = _staged_view(entity, first)
    second = evaluate(view)
    chosen_id = second.current_project_id_set
    if chosen_id:
        chosen = next((p for p in reversed(second.projects_add_or_update) if p.id == chosen_id), None) or view.strategic.projects.get(chosen_id)
        if chosen is not None and _repeats(ended, chosen):
            return first
    return first.merge(second)
