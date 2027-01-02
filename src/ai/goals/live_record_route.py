# Compliance IDs: STRAT-289
"""Where a winning goal's live record of its kind goes: continue, resume, make current, or become a switch candidate.

TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED (divergence 2.143). Pure reads of the entity: nothing here writes state; the caller
carries the returned `StrategicUpdate` through the authoritative apply path.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Callable, Mapping, Optional, Sequence

from src.ai.goals.base import OpeningStepKind
from src.ai.goals.escalation import escalated_need_wins
from src.ai.goals.opening_steps import (
    SEARCHED_OUT,
    food_search_probe,
    hunger_ranked_body,
    opening_steps,
)
from src.core.active_goal_choice_trace import TIER5_WINNER_UTILITY_FLOOR
from src.core.agreed_task import is_agreed_task_objective
from src.core.danger_report_objective import is_report_objective
from src.core.navigation_purpose import OBJECTIVE_WALK_MODES
from src.core.state import EntityState
from src.core.strategic import (
    LEAVE_SPOT_TARGET_ID,
    NEED_PROJECT_KINDS,
    OWN_LAND_TARGET_ID,
    RESTING_TARGET_IDS,
    SEARCH_TARGET_ID,
    SEEK_WORK_TARGET_ID,
    BlockerState,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectEnd,
    ProjectKind,
    ProjectState,
    ProjectStatus,
    end_record,
    ended_blocker_stamps,
    is_live_project,
    is_resting_step,
    live_projects,
    project_target_matches,
    same_kind,
    same_kind_record,
    scores_project,
    supersede_record,
)
from src.core.updates import StrategicUpdate
from src.engine.building_services import SERVICE_KINDS, offers_work
from src.engine.errand_ways import way_has_offer
from src.engine.ground_walk import ground_remains
from src.engine.known_places import PROBE_TOO_DARK, known_place
from src.engine.lesson import stands_by_teacher
from src.engine.mending import carried_kit, needs_mending
from src.engine.news import can_ask, nothing_to_tell
from src.engine.work_shift import meal_in_reach, repoint_to_consume, shift_held
from src.strategy.destination_suppression import given_up
from src.strategy.errand import ERRAND_ACTS, ErrandWorld, errand_closed

_ERRAND_WORLD = ErrandWorld(ground_remains=ground_remains, can_ask=can_ask, nothing_to_tell=nothing_to_tell, offer=way_has_offer, stands_by_teacher=stands_by_teacher,
                            needs_mending=needs_mending, carries_kit=lambda body: carried_kit(body) is not None)


@dataclass(frozen=True, slots=True)
class LiveRecordRoute:
    """The live record of the winning goal's kind, whether its target matches, and what to do with it.

    `update` is set when the record is dealt with here (continue, resume, make current): the caller returns it with its own bookkeeping deltas. `orphan` is set for a record at
    the matching target while ANOTHER live project is current, an ACTIVE one or a paused one as it would be resumed: it goes through the switch check as the candidate."""
    existing: Optional[ProjectState]
    target_matches: bool
    update: Optional[StrategicUpdate] = None
    orphan: Optional[ProjectState] = None


def errand_record_closed(state: Any, body: EntityState, project: ProjectState) -> Optional[ProjectState]:
    """``strategy.errand.errand_closed`` with the engine reads, which the strategic pass may not import."""
    return errand_closed(state, body, project, world=_ERRAND_WORLD)


def hunger_way_closed(state: Any, body: EntityState, project: ProjectState, current_tick: int) -> Optional[ProjectState]:
    """A hunger project whose own way closed, ended ``ABANDONED`` / ``PLACE_GONE``, or None. Two ways close. A search the body cannot see to go on with (``PROBE_TOO_DARK``), or has no cell left for (the SEARCH step's
    own ``SEARCHED_OUT``): it does what else it would do at that hour, and searches on when it can see or a mark has faded; a walk to a place it remembers is no search and goes on in the dark. And a plant or other node the body itself remembers as not open: it does not know how long a bare
    plant stays bare, so it does not wait, and its memory of the plant keeps it from choosing it again. A node it no longer remembers, a building, a carcass and a living target are left as they are."""
    if str(getattr(project.kind, "value", project.kind)) != "hunger":
        return None
    active = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if active is None or active.target_entity_id is not None:
        return None
    if active.target == SEARCH_TARGET_ID:
        closed = food_search_probe(body, state) == PROBE_TOO_DARK or opening_steps(body, state)[-1].reason == SEARCHED_OUT  # the cheap probe first; SEARCH is the last step
    else:
        node = known_place(body, f"node:{active.target}")  # a building's id can equal a node's: the place says which the step is for
        closed = node is not None and not node.seen_state.open and active.target_position is not None and tuple(node.position) == tuple(active.target_position)
    return end_record(project, ProjectStatus.ABANDONED, ProjectEnd.PLACE_GONE, current_tick) if closed else None


def _earn_objective(state: Any, objective: Any, candidate_target_id: Any) -> bool:
    """True when the objective is an EARN step toward a way the candidate no longer needs: it targets the seek-work town centre (`SEEK_WORK_TARGET_ID`), or a building (not the candidate's own
    target) the subject earns at: one that buys goods (a kind in `SERVICE_KINDS["SELL"]`) or offers a shift (`building_services.offers_work`). No typed marker exists on an objective, so it is
    read from the building the target names, with the predicates the sale and shift steps use."""
    target = getattr(objective, "target", None)
    if target is None or str(target) == str(candidate_target_id):
        return False
    if target == SEEK_WORK_TARGET_ID:
        return True
    try:
        building = state.buildings.get(int(target))
    except (TypeError, ValueError):
        return False
    return building is not None and (building.kind in SERVICE_KINDS["SELL"] or offers_work(building))


def _consume_way_open(entity: EntityState, state: Any, best_candidate: Any) -> bool:
    """True when the candidate IS the direct way to meet the need, open now and ADMITTED to this subject (the one admission rule, which carries the coin trait): hunger: a candidate that
    names its target with no opening step while `work_shift.meal_in_reach` holds (the INN_MEAL way's own test, the one the arrival also reads); fatigue: a candidate that carries a target
    (SleepScorer targets a bed `admits_at(entity, inn, "REST", state)` delivers to this subject, a paid bed or a free home's, or with no such bed the body's own tile, `rest_here`, divergence 2.267)."""
    if best_candidate.target_id is None:
        return False
    if str(getattr(best_candidate.kind, "value", best_candidate.kind)) == "hunger":
        return best_candidate.opening_step is None and meal_in_reach(state, entity)
    return True


def repoint_earn_to_consume(entity: EntityState, state: Any, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """A need project made while the subject could not pay keeps its EARN objective after the coin is in hand (the objective is frozen at the way it was made with, and the switch check
    refuses a same-need candidate): the subject then starts NEW shifts with the meal affordable. When the existing record is the CURRENT project of a need kind (`NEED_PROJECT_KINDS`),
    its active objective is an EARN step (`_earn_objective`), the candidate is the direct consume way open now (`_consume_way_open`) and no shift is running, return an update that
    RE-POINTS the same project's active objective to the candidate's target (same project id, no new project, no switch check). A shift already held is not cut: the re-point comes at the
    next decision after it ends (`work_shift.shift_held`). Otherwise None (behaviour unchanged)."""
    if existing.id != entity.strategic.current_project_id or str(getattr(existing.kind, "value", existing.kind)) not in NEED_PROJECT_KINDS:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or not _earn_objective(state, active, best_candidate.target_id) or not _consume_way_open(entity, state, best_candidate):
        return None
    if shift_held(entity):
        return None  # a shift held in progress runs to its end (the wage law is unchanged); the next decision after it re-points
    kind_str = getattr(best_candidate.kind, "value", best_candidate.kind)
    return repoint_to_consume(existing, kind_str, best_candidate.target_id, best_candidate.target_pos, best_candidate.target_entity_id)  # the one re-point, shared with the arrival


def repoint_search_to_known_way(entity: EntityState, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """A need project whose active objective is the SEARCH leg (`SEARCH_TARGET_ID`) can ALWAYS be pre-empted (designer ruling, S2a): when the candidate now names a known way (a target other than the
    search, from any step that is open: forage, scavenge, hunt, earn, ask, the inn) the SAME project (same id) is re-pointed to it through the one re-point (`repoint_to_consume`), not dropped
    and recreated. General, not a threat special case: a newly perceived node or carcass is the same case. Otherwise None."""
    if existing.id != entity.strategic.current_project_id or str(getattr(existing.kind, "value", existing.kind)) not in NEED_PROJECT_KINDS:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or getattr(active, "target", None) != SEARCH_TARGET_ID:
        return None
    if best_candidate.target_id is None or best_candidate.target_id == SEARCH_TARGET_ID or getattr(best_candidate, "opening_step", None) is OpeningStepKind.SEARCH:
        return None
    kind_str = getattr(best_candidate.kind, "value", best_candidate.kind)
    return repoint_to_consume(existing, kind_str, best_candidate.target_id, best_candidate.target_pos, best_candidate.target_entity_id)


def repoint_resting_step(entity: EntityState, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """A sleep or recover project with no bed (`is_resting_step`) is re-pointed when its goal names something else: a bed, or the other of resting here and walking to the tile to rest on. The SAME
    project (`repoint_to_consume`), never a second record of the kind. Otherwise None."""
    kind = str(getattr(existing.kind, "value", existing.kind))
    if existing.id != entity.strategic.current_project_id or kind not in ("fatigue", "recover"):
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if not is_resting_step(active):
        return None
    if best_candidate.target_id is None or best_candidate.target_id == active.target:
        return None
    return repoint_to_consume(existing, kind, best_candidate.target_id, best_candidate.target_pos, best_candidate.target_entity_id)


def repoint_hunt_to_nearer(entity: EntityState, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """A hunt whose step now names another prey (`opening_steps` decides when): the SAME project goes after it, and the step for the quarry left behind ends FAILED, it was not taken. Otherwise None."""
    if existing.id != entity.strategic.current_project_id or not same_kind(existing, GoalKind.HUNGER) or best_candidate.opening_step is not OpeningStepKind.HUNT:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or active.target_entity_id is None:
        return None
    kind_str = getattr(best_candidate.kind, "value", best_candidate.kind)
    update = repoint_to_consume(existing, kind_str, best_candidate.target_id, best_candidate.target_pos, best_candidate.target_entity_id)
    [repointed] = update.projects_add_or_update
    objectives = [replace(o, status=ObjectiveStatus.FAILED) if o.id == active.id else o for o in repointed.objectives]   # the one re-point ends a step as met
    return replace(update, projects_add_or_update=[replace(repointed, objectives=objectives)])


def repoint_off_given_up_place(entity: EntityState, state: Any, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """A current project whose place the body has given up on (`given_up`), when its goal now names another one: the SAME project goes there, and the step for the place left behind ends FAILED. Without
    this the switch check compares the goal with itself and the body stands before the closed place. A step on a creature or an errand is left alone (they end by their own rules). Otherwise None."""
    if existing.id != entity.strategic.current_project_id or not isinstance(existing.kind, GoalKind) or existing.kind == GoalKind.COMBAT_ENGAGE:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or active.target_entity_id is not None or active.errand_act is not None or active.target_position is None:
        return None
    body = hunger_ranked_body(entity, state) if existing.kind == GoalKind.HUNGER else entity
    if best_candidate.target_id is None or not given_up(body, active.target_position, state.tick, existing.kind, OBJECTIVE_WALK_MODES):
        return None
    update = repoint_to_consume(existing, existing.kind.value, best_candidate.target_id, best_candidate.target_pos, best_candidate.target_entity_id)
    [repointed] = update.projects_add_or_update
    objectives = [replace(o, status=ObjectiveStatus.FAILED) if o.id == active.id else o for o in repointed.objectives]
    return replace(update, projects_add_or_update=[replace(repointed, objectives=objectives)])


def repoint_report_to_seen(entity: EntityState, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """An answer walking to a reported place, when the candidate now names a hostile body the subject sees: the SAME project (same id, no switch check) resolves the report step and takes a DEFEAT_ENEMY
    step on that body, with the candidate's score (else it would keep the lower heard score and lose later switches too easily). Otherwise None."""
    if existing.id != entity.strategic.current_project_id or best_candidate.target_entity_id is None:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or not is_report_objective(existing, active):
        return None
    kind_str = getattr(best_candidate.kind, "value", best_candidate.kind)
    fresh = ObjectiveState(id=f"{kind_str}_{best_candidate.target_id}", kind=ObjectiveKind.DEFEAT_ENEMY, target=best_candidate.target_id, target_position=best_candidate.target_pos,
                           target_entity_id=best_candidate.target_entity_id, status=ObjectiveStatus.ACTIVE)
    objectives = [replace(o, status=ObjectiveStatus.RESOLVED) if o.id == active.id else o for o in existing.objectives if o.id != fresh.id] + [fresh]
    repointed = replace(existing, objectives=objectives, active_objective_id=fresh.id, score=best_candidate.utility)
    return StrategicUpdate(projects_add_or_update=[repointed], current_objective_id_set=fresh.id)


# Objectives whose ``target_id`` stays the same while their position moves, by project kind, so the record follows the position instead of counting as a new goal.
_MOVING_TARGET_IDS: Mapping[str, frozenset[str]] = MappingProxyType({
    # a need's search walks to the next unswept cell, seek-work to a known settlement place, a rest-here step follows the body and a rest-spot walk moves when its tile is no longer allowed
    **{kind: frozenset({SEARCH_TARGET_ID, SEEK_WORK_TARGET_ID}) | RESTING_TARGET_IDS for kind in NEED_PROJECT_KINDS},
    "recover": RESTING_TARGET_IDS,  # a recover project rests with no bed too
    "own_land": frozenset({OWN_LAND_TARGET_ID}),  # the rounds' point changes by the period, and a given-up point is skipped
    "leave_land": frozenset({LEAVE_SPOT_TARGET_ID}),  # the harmless tile moves when it is no longer allowed
})


def _target_position_moves(existing: ProjectState, active: Any) -> bool:
    """True for a step whose ``target_id`` is constant while its position moves: a reported answer's place, an agreed task's told place, an errand whose act is ``moving``, or one of ``_MOVING_TARGET_IDS``."""
    spec = ERRAND_ACTS.get(getattr(active, "errand_act", None) or "")
    if is_report_objective(existing, active) or is_agreed_task_objective(active) or (spec is not None and spec.moving):
        return True
    kind = str(getattr(existing.kind, "value", existing.kind))
    return getattr(active, "target", None) in _MOVING_TARGET_IDS.get(kind, frozenset())


def retarget_search_objective(entity: EntityState, existing: ProjectState, best_candidate: Any) -> Optional[StrategicUpdate]:
    """The SEARCH, SEEK_WORK and resting steps keep one constant ``target_id`` while their target POSITION moves (the next unswept cell, a known settlement place), so a need project on that objective matched the candidate and
    kept the position it was made with: the body reached it and stood there (designer ruling on the forage trace, S2a Q1). When the existing record is the CURRENT need project and its active objective is on
    ``SEARCH_TARGET_ID`` or ``SEEK_WORK_TARGET_ID`` and the candidate names that same target at a different position, return an update that re-points the SAME objective (same project id, same objective id,
    status unchanged) to the candidate's current ``target_pos``: a typed ``projects_add_or_update`` record, nothing free-form. A recover project resting where the body stands
    (``REST_HERE_TARGET_ID``) follows the body the same way. Otherwise None (behaviour unchanged)."""
    if existing.id != entity.strategic.current_project_id:
        return None
    active = next((o for o in existing.objectives if o.id == existing.active_objective_id), None)
    if active is None or not _target_position_moves(existing, active) or best_candidate.target_id != active.target:
        return None
    new_pos = best_candidate.target_pos
    tp = getattr(active, "target_position", None)
    if new_pos is None or (tp is not None and tuple(tp) == tuple(new_pos)):
        return None
    objectives = [replace(o, target_position=new_pos) if o.id == active.id else o for o in existing.objectives]
    return StrategicUpdate(projects_add_or_update=[replace(existing, objectives=objectives)])


def _step_at_candidate(project: ProjectState, best_candidate: Any) -> ProjectState:
    """`project` with its resting step, or its walk off harmful land, moved to the candidate's tile. A record that was not current kept the tile it was made on, and the strategic pass writes that
    tile as the navigation target the moment the record is current again: the body would walk back to where it first lay down. Any other record is returned as it is."""
    active = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    rests = is_resting_step(active) and best_candidate.target_id in RESTING_TARGET_IDS
    leaves = active is not None and active.target == best_candidate.target_id == LEAVE_SPOT_TARGET_ID
    if active is None or not (rests or leaves) or best_candidate.target_pos is None:
        return project
    if active.target == best_candidate.target_id and active.target_position is not None and tuple(active.target_position) == tuple(best_candidate.target_pos):
        return project
    moved = replace(active, target=best_candidate.target_id, target_position=best_candidate.target_pos)
    return replace(project, objectives=[moved if o.id == active.id else o for o in project.objectives])


def _resumed_at_candidate(update: Optional[StrategicUpdate], project_id: str, best_candidate: Any) -> StrategicUpdate:
    """The resume's update with the resumed record's step moved to the candidate's tile (`_step_at_candidate`)."""
    if update is None:
        return StrategicUpdate()
    moved = [_step_at_candidate(p, best_candidate) if p.id == project_id else p for p in update.projects_add_or_update]
    return replace(update, projects_add_or_update=moved)


def _resting_record_taken_up(entity: EntityState, existing: ProjectState, best_candidate: Any) -> bool:
    """True when `existing` is a resting record that is NOT current and the candidate rests too, under either resting id: the same goal, so the record is taken up again, never superseded."""
    if existing.id == entity.strategic.current_project_id or best_candidate.target_id not in RESTING_TARGET_IDS:
        return False
    return is_resting_step(next((o for o in existing.objectives if o.id == existing.active_objective_id), None))


def needs_a_new_place(entity: EntityState, score: Any) -> bool:
    """True when taking up `score` would add a live project: no live record of its kind (the lookup `route_live_record` continues or resumes from) and no escalated need, which is never refused
    a place (`escalated_need_wins`), nor is a `last_resort` goal. With no place free the competition leaves such a goal out before the pick (TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE)."""
    return not score.last_resort and pursued_record(entity, score) is None and not escalated_need_wins(entity, score.kind)


def pursued_record(entity: EntityState, score: Any) -> Optional[ProjectState]:
    """The live record ``score`` pursues: the one it names, else the kind's (`same_kind_record`). A name with no live record is a scorer bug."""
    strat = entity.strategic
    if score.project_id is None:
        return same_kind_record(strat.projects, score.kind, strat.current_project_id)
    named = strat.projects.get(score.project_id)
    if named is None or not is_live_project(named):
        raise ValueError(f"body {entity.id}: the {getattr(score.kind, 'value', score.kind)} goal names project {score.project_id}, which is missing or ended")
    return named


# The goals whose project is stored under a ProjectKind (the dedicated candidate branches of the strategic pass), so no live record ever matches their own kind.
_GOALS_STORED_AS_A_PROJECT_KIND = frozenset({GoalKind.ADVENTURE_ROUTE, GoalKind.SOCIAL_CONTRACT, GoalKind.OCCUPATION_CHANGE})


def current_project_serves(entity: EntityState, score: Any) -> bool:
    """True when the live current project already serves `score`, so it needs no new place: one of the goals above, and a ProjectKind current project. The stored project does not say which of
    those goals made it, so a contract goal can keep an adventure project going (accepted; goes with TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS)."""
    strat = entity.strategic
    current = strat.projects.get(strat.current_project_id or "")
    return (score.kind in _GOALS_STORED_AS_A_PROJECT_KIND and current is not None and current.status == ProjectStatus.ACTIVE
            and isinstance(current.kind, ProjectKind))


def walk_at(record: ProjectState, target_pos: Optional[tuple[float, float]]) -> ProjectState:
    """``record`` with its active objective walking to ``target_pos``, for a record a goal names: its place can move while it
    stays the same effort. One already walking there is returned as it is."""
    if target_pos is None:
        return record
    objectives = [replace(o, target_position=target_pos) if o.id == record.active_objective_id and o.target_position != target_pos else o for o in record.objectives]
    return record if all(a is b for a, b in zip(objectives, record.objectives)) else replace(record, objectives=objectives)


def _walking(route: LiveRecordRoute, target_pos: Optional[tuple[float, float]]) -> LiveRecordRoute:
    """``route`` with the record it continues, resumes, makes current or contests walking to the candidate's place."""
    record = route.existing
    if record is None:
        return route
    if route.orphan is not None:
        return replace(route, orphan=walk_at(route.orphan, target_pos))
    if route.update is None:
        return route
    written = [walk_at(p, target_pos) if p.id == record.id else p for p in route.update.projects_add_or_update]
    if record.id not in [p.id for p in written] and walk_at(record, target_pos) is not record:
        written.append(walk_at(record, target_pos))
    return replace(route, update=replace(route.update, projects_add_or_update=written))


def route_live_record(entity: EntityState, best_candidate: Any, resume: Callable[[EntityState, str], Optional[StrategicUpdate]], state: Any) -> LiveRecordRoute:
    """`_route`, with a record the candidate names walking to the candidate's place (`walk_at`)."""
    route = _route(entity, best_candidate, resume, state)
    return route if best_candidate.project_id is None else _walking(route, best_candidate.target_pos)


def _resumed_route(entity: EntityState, existing: ProjectState, best_candidate: Any, resume: Callable[[EntityState, str], Optional[StrategicUpdate]]) -> LiveRecordRoute:
    """The route for a SUSPENDED record at the matching target: beside a live current project the resumed record is put through the switch check, else it is resumed. A resume
    that gives no record changes nothing: the update is empty, so no second record of the goal is made."""
    strat = entity.strategic
    resumed = _resumed_at_candidate(resume(entity, existing.id), existing.id, best_candidate)
    record = next((p for p in resumed.projects_add_or_update if p.id == existing.id), None)
    if record is not None and strat.current_project_id in live_projects(strat.projects):
        return LiveRecordRoute(existing, True, None, record)
    return LiveRecordRoute(existing, True, resumed)


def _route(entity: EntityState, best_candidate: Any, resume: Callable[[EntityState, str], Optional[StrategicUpdate]], state: Any) -> LiveRecordRoute:
    """The live record a goal of `best_candidate.kind` continues, resumes, makes current or contests the current project with (see the module docstring).

    The record is the one the candidate names, else the current project when it is of the kind, else the newest live one (`pursued_record`); a COMPLETED or ABANDONED record and storage order take no part. A named record matches at any target. A
    matching target never creates a same-target duplicate: the current project continues; a SUSPENDED record (as `resume` gives it) and an ACTIVE one that lost
    `current_project_id` (several writers clear it without ending the project) are taken up again, or, beside another live current project, contest it through the switch check.
    A different target returns the record with `update` None: the caller's candidate may supersede it, except that a current NEED project on an earn objective is re-pointed to the
    open consume way (`repoint_earn_to_consume`; `state` is required: a default would silently disable the re-point)."""
    strat = entity.strategic
    existing = pursued_record(entity, best_candidate)
    matches = existing is not None and (best_candidate.project_id is not None
                                        or project_target_matches(existing, best_candidate.target_id, best_candidate.target_entity_id, best_candidate.errand_act)
                                        or _resting_record_taken_up(entity, existing, best_candidate))
    if existing is not None and not matches:
        update = (repoint_earn_to_consume(entity, state, existing, best_candidate) or repoint_search_to_known_way(entity, existing, best_candidate)
                  or repoint_resting_step(entity, existing, best_candidate) or repoint_report_to_seen(entity, existing, best_candidate)
                  or repoint_hunt_to_nearer(entity, existing, best_candidate) or repoint_off_given_up_place(entity, state, existing, best_candidate))
        return LiveRecordRoute(existing, matches, update)
    if existing is None or not matches:
        return LiveRecordRoute(existing, matches)
    if existing.id == strat.current_project_id:
        return LiveRecordRoute(existing, matches, retarget_search_objective(entity, existing, best_candidate) or StrategicUpdate())
    if existing.status == ProjectStatus.SUSPENDED:
        return _resumed_route(entity, existing, best_candidate, resume)
    if strat.current_project_id and strat.current_project_id in live_projects(strat.projects):
        return LiveRecordRoute(existing, matches, None, _step_at_candidate(existing, best_candidate))
    moved = _step_at_candidate(existing, best_candidate)
    return LiveRecordRoute(existing, matches, StrategicUpdate(projects_add_or_update=[] if moved is existing else [moved], current_project_id_set=existing.id, current_objective_id_set=existing.active_objective_id))


def current_goal_goes_on(entity: EntityState, scores: Sequence[Any], left_out: Sequence[Any], resume: Callable[[EntityState, str], Optional[StrategicUpdate]],
                         state: Any) -> StrategicUpdate:
    """What the pass writes for the running project after another goal lost the switch check: the next step its own goal gives in this pass (the next search cell, the meal after the
    earning, the next round), if that goal's bid is one the pick would take (over the winner floor, with a target, not left out). Only an update that continues the CURRENT record is
    taken, never another record, a resume or a new project; else the update is empty and the record stays as it is."""
    current = entity.strategic.projects.get(entity.strategic.current_project_id or "")
    if current is None:
        return StrategicUpdate()
    own = next((s for s in scores if same_kind(current, s.kind) and scores_project(s, current) and s not in left_out
                and s.floor_utility >= TIER5_WINNER_UTILITY_FLOOR and (s.target_id is not None or s.target_pos is not None)), None)
    update = None if own is None else route_live_record(entity, own, resume, state).update
    if update is None or update.current_project_id_set not in (None, current.id) or any(p.id != current.id for p in update.projects_add_or_update):
        return StrategicUpdate()
    return update


def orphan_switch_candidate(route: LiveRecordRoute, candidate: ProjectState, utility: float, current_tick: int) -> ProjectState:
    """The project the switch check weighs: the orphan as a fresh commitment at today's utility, locked like any freshly switched-in project (min(t+10, t+50)); the stored score
    and lock are written only on a win. `same_kind` is class-strict, so the orphan is never a ProjectKind record: its score is on the utility scale like a new candidate's.
    Without an orphan the generated `candidate` is returned unchanged."""
    if route.orphan is None:
        return candidate
    return replace(route.orphan, score=utility, lock_until_tick=min(current_tick + 10, current_tick + 50))


def supersede_on_win(switch_up: Optional[StrategicUpdate], route: LiveRecordRoute, candidate: ProjectState, tick: Optional[int] = None, blockers: Optional[Mapping[str, BlockerState]] = None) -> Optional[StrategicUpdate]:
    """A winning candidate at a DIFFERENT target ends the live record of its kind, cap-neutral (the gate was not consulted). Only that one record ends; older same-kind duplicates
    are left to the existing trims. The update that makes the candidate current also ends the record, with the typed reason. A loss, or a matching target, changes nothing."""
    existing = route.existing
    if not switch_up or existing is None or route.target_matches or existing.id == candidate.id:
        return switch_up
    ended = supersede_record(existing, tick)
    return replace(switch_up, projects_add_or_update=[
        ended,
        *[p for p in switch_up.projects_add_or_update if p.id != existing.id],
    ], blockers_add_or_update=[*switch_up.blockers_add_or_update, *ended_blocker_stamps({**(blockers or {}), **{b.id: b for b in switch_up.blockers_add_or_update}}, [ended])])  # 2.214: the same update stamps the blocker a resolve_blocker's end names
