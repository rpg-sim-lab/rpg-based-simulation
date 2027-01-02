"""Lifecycle of an objective whose subject is a specific moving entity (typed ``target_entity_id``), and of a project that
serves a social contract.

TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES (entity-targeted objectives) and
TCK-20261005-SOCIAL-CONTRACT-OBJECTIVE-TARGETS-A-MOVING-COUNTERPARTY-AS-A-FIXED-POINT (contract projects). Pure, read-only:
the caller (``StrategicIntelligenceSystem.evaluate_strategic_intent``) emits the ``StrategicUpdate`` and the strategic work
queue (``StrategicWorkQueue``) uses the same predicate (``objective_outcome``) to schedule the evaluation, so the two can
never disagree about when an objective has ended.
"""
from __future__ import annotations

import re
from dataclasses import replace
from typing import TYPE_CHECKING, NamedTuple, Optional

from src.ai.goals.agreed_task import agreed_task_outcome
from src.ai.goals.opening_steps import hunt_end
from src.ai.goals.perceived_view import held_target_perceived
from src.ai.goals.present_threat import (
    Weighing,
    engagement_holds,
    engagement_is_weighed,
    fight_is_out_of_reach,
    threat_holds,
    with_reading,
)
from src.ai.goals.report_answer import report_outcome
from src.core.combat_constants import (
    CLEAR_TICKS,
    ENTITY_TARGET_PERCEPTION_RADIUS,
    RETREAT_ARRIVAL_RADIUS,
)
from src.core.danger_report_objective import is_report_objective
from src.core.strategic import (
    ContractStatus,
    GoalKind,
    ObjectiveStatus,
    ProjectEnd,
    ProjectStatus,
    end_record,
    note_threat_state,
    same_kind,
)

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.core.strategic import ObjectiveState, ProjectState



def entity_target_outcome(
    hero: "EntityState", state: "AuthoritativeState", objective: "ObjectiveState", project: Optional["ProjectState"] = None
) -> Optional[tuple[ObjectiveStatus, ProjectStatus]]:
    """Terminal (objective, project) status for an entity-targeted objective, or None while it holds.

      - target gone from state -> FAILED / ABANDONED
      - target not perceived by the hero now (no sense reaches it: PERC-02; for all but a hunt, also when outside ENTITY_TARGET_PERCEPTION_RADIUS) -> FAILED / ABANDONED
      - target dead and perceived (a body lying in reach is seen) -> RESOLVED / COMPLETED

    A hunt (``project`` is a hunger project) is held while its quarry is perceived, however far: noticing is the reach of a hunt.
    """
    if objective.target_entity_id is None:
        return None
    target = state.entities.get(objective.target_entity_id)
    if target is None:
        return ObjectiveStatus.FAILED, ProjectStatus.ABANDONED
    hx, hy = hero.navigation.position
    tx, ty = target.navigation.position
    hunt = project is not None and same_kind(project, GoalKind.HUNGER)
    if (not hunt and abs(tx - hx) + abs(ty - hy) > ENTITY_TARGET_PERCEPTION_RADIUS) or not held_target_perceived(hero, state, target):
        return ObjectiveStatus.FAILED, ProjectStatus.ABANDONED
    if not target.combat.alive:
        return ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED
    return None


_CONTRACT_PROJECT_ID = re.compile(r"proj_contract_(.+)_t\d+")


def contract_project_id(contract_id: object, tick: int) -> str:
    """The id of the project that serves ``contract_id``, created at ``tick``. The inverse is ``contract_id_of_project``;
    the strategic evaluator builds the id here, so the two cannot drift. ``contract_id`` is typed ``object`` because the
    evaluator reads it from untyped goal metadata, exactly as the f-string it replaced did."""
    return f"proj_contract_{contract_id}_t{tick}"


def contract_id_of_project(project_id: str) -> Optional[str]:
    """The contract a project serves, read back from its id, or None for a project that serves no contract."""
    match = _CONTRACT_PROJECT_ID.fullmatch(project_id)
    return match.group(1) if match else None


def contract_objective_outcome(
    hero: "EntityState", project: "ProjectState"
) -> Optional[tuple[ObjectiveStatus, ProjectStatus]]:
    """Terminal (objective, project) status for a project that serves a contract, or None while the contract holds.

    A contract objective exists to serve its contract, so it ends when the contract is no longer ACTIVE:
      - contract FULFILLED -> RESOLVED / COMPLETED
      - any other status, or the contract gone from the entity (failed, betrayed, expired, cancelled, reaped,
        or never made ACTIVE) -> FAILED / ABANDONED
    """
    contract_id = contract_id_of_project(project.id)
    if contract_id is None:
        return None
    contract = hero.strategic.contracts.get(contract_id)
    if contract is not None and contract.status == ContractStatus.ACTIVE:
        return None
    if contract is not None and contract.status == ContractStatus.FULFILLED:
        return ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED
    return ObjectiveStatus.FAILED, ProjectStatus.ABANDONED


class ObjectiveOutcome(NamedTuple):
    """How an objective ended: the terminal (objective, project) status, and the typed ``ended_by`` when the end is one of the typed ones (None otherwise)."""

    objective: ObjectiveStatus
    project: ProjectStatus
    ended_by: Optional[ProjectEnd] = None


def retreat_outcome(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", objective: "ObjectiveState", weighing: Weighing = Weighing()
) -> Optional[ObjectiveOutcome]:
    """Terminal outcome of a COMBAT_RETREAT project, or None: the retreat COMPLETES (RESOLVED / COMPLETED, THREAT_CLEARED) when `present_threat_to` has stopped holding (the test the
    scorer adopts it on, read at ``state.tick``) AND the subject is clear of it: it has reached the retreat's destination, or no present threat has held for CLEAR_TICKS
    consecutive ticks (``project.cleared_since``, kept by `retreat_window_update`). Threat gone alone ends nothing: a hurt subject that merely lost sight of its attacker keeps walking."""
    if threat_holds(hero, state, weighing):
        return None
    clear = ObjectiveOutcome(ObjectiveStatus.RESOLVED, ProjectStatus.COMPLETED, ProjectEnd.THREAT_CLEARED)
    destination = objective.target_position
    if destination is not None and abs(hero.navigation.position[0] - destination[0]) + abs(hero.navigation.position[1] - destination[1]) < RETREAT_ARRIVAL_RADIUS:
        return clear
    if project.cleared_since is not None and state.tick - project.cleared_since >= CLEAR_TICKS:
        return clear
    return None


def retreat_window_update(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", weighing: Weighing = Weighing()
) -> Optional["ProjectState"]:
    """The COMBAT_RETREAT ``project`` with its clear window moved by this tick's observation (opened on the first tick without a present threat, dropped when one returns), or None
    when nothing changes (another kind, not ACTIVE, or the window already stands). Pure; the evaluator wraps the record in its StrategicUpdate and the work queue schedules on it."""
    if project.kind != GoalKind.COMBAT_RETREAT:
        return None
    noted = note_threat_state(project, threat_holds(hero, state, weighing), state.tick)
    return None if noted is project else noted


def objective_outcome(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", objective: "ObjectiveState", weighing: Weighing = Weighing()
) -> Optional[ObjectiveOutcome]:
    """The one predicate for "has this project's active objective ended": a retreat by its threat, entity-targeted objectives by their target, contract projects
    by their contract, a reported answer by its report, an agreed task by the helper's entry. Shared by the evaluator and the work queue."""
    if project.kind == GoalKind.COMBAT_RETREAT:
        return retreat_outcome(hero, state, project, objective, weighing)
    if project.kind == GoalKind.AGREED_TASK:
        told = agreed_task_outcome(hero, state, objective)
        return None if told is None else ObjectiveOutcome(*told)
    if is_report_objective(project, objective):
        reported = report_outcome(hero, state, objective)
        return None if reported is None else ObjectiveOutcome(*reported)
    outcome = entity_target_outcome(hero, state, objective, project) if objective.target_entity_id is not None else contract_objective_outcome(hero, project)
    if outcome is None and objective.target_entity_id is not None:
        why = _chase_end(hero, state, project, state.entities[objective.target_entity_id], weighing)
        if why is not None:
            return ObjectiveOutcome(ObjectiveStatus.FAILED, ProjectStatus.ABANDONED, why)
    if outcome is None and _engagement_not_worth_it(hero, state, project, objective, weighing):
        outcome = ObjectiveStatus.FAILED, ProjectStatus.ABANDONED
    return None if outcome is None else ObjectiveOutcome(*outcome)


def _chase_end(hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", other: "EntityState", weighing: Weighing) -> Optional[ProjectEnd]:
    """Why a hunt or a fight goal's walk after ``other``, still perceived and alive, ends, or None while it holds. Another goal's walk to a body is left alone."""
    if same_kind(project, GoalKind.HUNGER):
        return hunt_end(hero, state, other, weighing.policy)
    if same_kind(project, GoalKind.COMBAT_ENGAGE) and fight_is_out_of_reach(hero, state, other):
        return ProjectEnd.QUARRY_UNREACHABLE
    return None


def _engagement_not_worth_it(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", objective: "ObjectiveState", weighing: Weighing
) -> bool:
    """True when an engagement the subject chose has a target that no longer passes ``still_beats_keeping_away``, asked only on the ticks of
    ``engagement_end_is_asked``."""
    if objective.target_entity_id is None or not engagement_is_weighed(hero, state.tick, project, objective, weighing):
        return False
    return not engagement_holds(hero, state.entities[objective.target_entity_id], state, weighing)


def closing_weighing(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", weighing: Weighing = Weighing()
) -> Weighing:
    """``weighing`` with the one danger reading that closing ``project`` this tick weighs, or unchanged when it weighs none."""
    if project.kind == GoalKind.COMBAT_RETREAT:
        return with_reading(hero, state, weighing)
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if objective is None or not engagement_is_weighed(hero, state.tick, project, objective, weighing) or entity_target_outcome(hero, state, objective, project) is not None:
        return weighing
    return with_reading(hero, state, weighing)


def project_transition_pending(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", objective: "ObjectiveState", weighing: Weighing = Weighing()
) -> bool:
    """True when `close_entity_target_project` would return a record this tick: the objective has ended, or a retreat's clear window moves. The work queue's schedule for it."""
    held = closing_weighing(hero, state, project, weighing)
    if objective_outcome(hero, state, project, objective, held) is not None:
        return True
    return retreat_window_update(hero, state, project, held) is not None


def close_entity_target_project(
    hero: "EntityState", state: "AuthoritativeState", project: "ProjectState", weighing: Weighing = Weighing()
) -> Optional["ProjectState"]:
    """The project with its active objective closed (entity-targeted, or serving a contract), or None while it holds.

    A COMBAT_RETREAT whose clear window moves this tick (opens, or drops as a threat returns) is returned ACTIVE with the new ``cleared_since``; the caller keeps it current.
    The name predates the contract case and is kept because the mechanism registry cites it. Kept out of
    ``evaluate_strategic_intent`` (already far over the complexity limits): the caller only wraps the returned
    project in its ``StrategicUpdate``.
    """
    objective = next((o for o in project.objectives if o.id == project.active_objective_id), None)
    if objective is None:
        return None
    outcome = objective_outcome(hero, state, project, objective, weighing)
    if outcome is None:
        return retreat_window_update(hero, state, project, weighing)
    closed = replace(objective, status=outcome.objective)
    ended = replace(project, objectives=[closed if o.id == closed.id else o for o in project.objectives])
    if outcome.ended_by is not None:
        return end_record(ended, outcome.project, outcome.ended_by, state.tick)
    return replace(ended, status=outcome.project)
