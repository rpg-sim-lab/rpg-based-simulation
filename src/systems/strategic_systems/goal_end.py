"""A goal pass that ends the current project chooses the next one in the same pass.

Without this the body holds no goal until its next goal pass, a whole cadence later. Pure: nothing here writes state. The second choice is
made on the subject as the next pass would see it (the staged update overlaid on the strategic fields that pass reads), and its writes are
merged behind the first ones. A goal pass also reads the subject out of the state (a party follower reads its leader there, and a body can
be its own leader), so the state it gets holds the same view. Only `intelligence.py` imports this module.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace
from typing import Any, Callable, Optional

from src.core.immutability import shallow_freeze
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import ProjectState, ProjectStatus, project_target_matches
from src.core.updates import StrategicUpdate

_ENDED = (ProjectStatus.COMPLETED, ProjectStatus.ABANDONED)


def _merged(current: Mapping[str, Any], written: Iterable[Any], removed: Iterable[str]) -> dict[str, Any]:
    merged = dict(current)
    merged.update((item.id, item) for item in written)
    for item_id in removed:
        merged.pop(item_id, None)
    return merged


def _staged_view(entity: EntityState, update: StrategicUpdate) -> EntityState:
    """``entity`` as the next goal pass would read it: the strategic fields that pass reads, with ``update`` overlaid. A test holds these fields
    equal to what the authoritative apply stores, for every way a pass ends a goal."""
    strat = entity.strategic
    boredom = dict(strat.boredom)
    for kind, delta in (update.boredom_delta or {}).items():
        boredom[kind] = boredom.get(kind, 0.0) + delta
    turning_points = shallow_freeze([*strat.turning_points, *update.turning_points_add][-getattr(strat.profile, "max_turning_points", 20):])   # a tuple, as apply stores it
    view = replace(
        strat,
        projects=_merged(strat.projects, update.projects_add_or_update, update.projects_remove),
        blockers=_merged(strat.blockers, update.blockers_add_or_update, update.blockers_remove),
        leads=_merged(strat.leads, update.leads_add_or_update, update.leads_remove),
        concerns=_merged(strat.concerns, update.concerns_add_or_update, update.concerns_remove),
        boredom=boredom,
        turning_points=turning_points,
        current_project_id=strat.current_project_id if update.current_project_id_set is None else update.current_project_id_set,
        current_objective_id=strat.current_objective_id if update.current_objective_id_set is None else update.current_objective_id_set,
    )
    return replace(entity, strategic=view)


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


def goal_pass_input(state: AuthoritativeState, entity: EntityState, staged: StrategicUpdate) -> tuple[AuthoritativeState, EntityState]:
    """The state and the subject that pass reads. When ``staged`` ended the current project the state holds the view, as for a second choice."""
    view = goal_pass_view(entity, staged)
    if _ended_record(entity, staged) is None:
        return state, view
    return replace(state, entities={**state.entities, view.id: view}), view


def _chosen_repeats(ended: ProjectState, view: EntityState, update: StrategicUpdate) -> bool:
    chosen_id = update.current_project_id_set
    if not chosen_id:
        return False
    chosen = next((p for p in reversed(update.projects_add_or_update) if p.id == chosen_id), None) or view.strategic.projects.get(chosen_id)
    return chosen is not None and _repeats(ended, chosen)


def without_repeat(entity: EntityState, staged: StrategicUpdate, view: EntityState, intent: StrategicUpdate) -> StrategicUpdate:
    """``intent``, the goal pass that followed ``staged``, or nothing when it would take up again what ``staged`` ended."""
    ended = _ended_record(entity, staged)
    return StrategicUpdate() if ended is not None and _chosen_repeats(ended, view, intent) else intent


def choose_after_end(entity: EntityState, first: StrategicUpdate, state: AuthoritativeState,
                     evaluate: Callable[[AuthoritativeState, EntityState], StrategicUpdate]) -> StrategicUpdate:
    """``first``, followed by the choice ``evaluate`` makes on the subject without its just-ended project. ``first`` alone when it ended
    nothing, or when that choice would repeat what just ended (the subject then waits for its next pass, so a goal cannot end and return at once)."""
    ended = _ended_record(entity, first)
    if ended is None:
        return first
    view = _staged_view(entity, first)
    # A copy through the constructor: it drops the caches that hold entity objects and keeps those keyed on places. `state` is not written.
    second = evaluate(replace(state, entities={**state.entities, view.id: view}), view)
    return first if _chosen_repeats(ended, view, second) else first.merge(second)
