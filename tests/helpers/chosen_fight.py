"""Staging for tactical rows that expect a fight: since the scored brain an idle enemy is not struck on sight, so a row stages either a chosen fight
or a blow already landed."""
from __future__ import annotations

from dataclasses import replace

from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.strategic import GoalKind, ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState, ProjectStatus


def choosing(me, quarry: int):
    """``me`` with an active engage project whose objective is to defeat ``quarry``."""
    objective = ObjectiveState(id="step", kind=ObjectiveKind.DEFEAT_ENEMY, target=str(quarry), target_entity_id=quarry, status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p", kind=GoalKind.COMBAT_ENGAGE, status=ProjectStatus.ACTIVE, score=100.0, objectives=[objective], active_objective_id="step")
    return replace(me, strategic=replace(me.strategic, projects={"p": project}, current_project_id="p", current_objective_id="step"))


def struck_by(me, *attackers: int, tick: int):
    """``me`` as a body that took a blow of 1 from each of ``attackers`` at ``tick``."""
    return replace(me, combat=replace(me.combat, last_hit_tick=tick, last_attacker_id=attackers[0], last_hit_attackers=attackers,
                                      last_hit_damages=(1,) * len(attackers), last_hit_damage=1))


def holding_strike(me, target: int, *, tick: int):
    """``me`` with a held STRIKE on ``target``."""
    return replace(me, task=replace(me.task, held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (target,)), tick)))
