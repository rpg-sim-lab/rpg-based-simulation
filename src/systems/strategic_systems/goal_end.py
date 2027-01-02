"""A goal pass that ends the current project chooses the next one in the same pass.

Without this the body holds no goal until its next goal pass, a whole cadence later. Pure: nothing here writes state. The second choice is
made on the subject as the next pass would see it (the staged update overlaid on the strategic fields that pass reads), and its writes are
merged behind the first ones. The pass gets the view as its subject and the state as it is: whatever reads the subject takes the body it was
handed, not the one the state holds (a party follower that is its own leader included). Only `intelligence.py` imports this module.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace
from typing import Any, Callable, Optional

from src.core.cognition_write import read_through_cognition
from src.core.immutability import shallow_freeze
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import (
    ProjectState,
    ProjectStatus,
    project_target_matches,
    with_project_scores,
)
from src.core.updates import EntityUpdate, StrategicUpdate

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
        projects=dict(with_project_scores(_merged(strat.projects, update.projects_add_or_update, update.projects_remove), update.project_scores_set, replace)),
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


def with_what_it_learned(entity: EntityState, staged: EntityUpdate) -> EntityState:
    """``entity`` with the knowledge this tick has staged for it, so that a goal chosen now is chosen with it: a body whose blow has just killed knows where its
    victim fell (2.363). ``entity`` itself when nothing was staged."""
    cognition = read_through_cognition(entity.cognition, staged)
    return entity if cognition is entity.cognition else replace(entity, cognition=cognition)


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
    """True when ``chosen`` would take the ended record's id, or is the same kind at the same target (never true of two ``named_only`` records)."""
    if chosen.id == ended.id:
        return True
    if ended.named_only or chosen.named_only:
        return False
    step = next((o for o in chosen.objectives if o.id == chosen.active_objective_id), None)
    target, target_entity, act = (step.target, step.target_entity_id, step.errand_act) if step is not None else (None, None, None)
    return chosen.kind == ended.kind and project_target_matches(ended, target, target_entity, act)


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


def behind_suspension(entity: EntityState, staged: StrategicUpdate, intent: StrategicUpdate) -> StrategicUpdate:
    """``intent`` without the writes that would make ACTIVE again a current project ``staged`` suspended and cleared (the goal pass still reads it
    as current: the suspension is not overlaid on its view, so the project cannot be paused and resumed in one tick). A write that ends the record,
    one that makes it current again, the writes of other records and all bookkeeping stay."""
    current = entity.strategic.current_project_id
    if not current or staged.current_project_id_set != "" or intent.current_project_id_set == current:
        return intent
    record = next((p for p in reversed(staged.projects_add_or_update) if p.id == current), None)
    if record is None or record.status != ProjectStatus.SUSPENDED:
        return intent
    kept = [p for p in intent.projects_add_or_update if p.id != current or p.status != ProjectStatus.ACTIVE]
    return replace(intent, projects_add_or_update=kept, current_objective_id_set=intent.current_objective_id_set if intent.current_project_id_set else None)


def choose_after_end(entity: EntityState, first: StrategicUpdate, state: AuthoritativeState,
                     evaluate: Callable[[AuthoritativeState, EntityState], StrategicUpdate]) -> StrategicUpdate:
    """``first``, followed by the choice ``evaluate`` makes on the subject without its just-ended project. ``first`` alone when it ended
    nothing, or when that choice would repeat what just ended (the subject then waits for its next pass, so a goal cannot end and return at once)."""
    ended = _ended_record(entity, first)
    if ended is None:
        return first
    view = _staged_view(entity, first)
    second = evaluate(state, view)
    return first if _chosen_repeats(ended, view, second) else first.merge(second)
