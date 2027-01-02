"""Who the scored brain may strike, and who it has chosen to fight. Pure reads; no state is written here."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.core.enums import ReasonCode
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ProjectStatus,
    gives_direction,
    same_kind,
)
from src.engine.appraisal import can_eat, strong_enough_to_stand, strong_enough_to_start
from src.engine.legality import LegalityServiceV2
from src.engine.side_defence import perceives_attacker_of_my_side

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext

# The answers of ``verify_attack_legality`` (with the readiness bypass) that come after its permission test: the pair is permitted and only the place is wrong.
_PERMITTED_PAIR = frozenset({ReasonCode.LEGAL, ReasonCode.OUT_OF_RANGE, ReasonCode.LOS_OBSTRUCTED})


def may_start_on(me: "EntityState", other: "EntityState", state: "JudgementContext", band_gap: Optional[int] = None) -> bool:
    """False when ``other`` could eat me, has taken no hp from me in the open fight, and I am not ``strong_enough_to_start`` on it (a tie is "cannot", except for a starving body
    that can eat it). Against a perceived body that a held report names as having struck my side, ``strong_enough_to_stand`` also permits (a tie is enough for a body that
    stands for its side). ``band_gap`` is the caller's judgement of the pair (my band minus the other's), so one turn judges it once."""
    if not can_eat(other, me):
        return True
    record = me.combat.fight_record
    if record is not None and record.hurt_by(other.id):
        return True
    if perceives_attacker_of_my_side(me, other, state, wild_only=False) and strong_enough_to_stand(me, other, state, band_gap=band_gap):
        return True
    return strong_enough_to_start(me, other, state, band_gap=band_gap)


def pair_permitted(me: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when the law permits ``me`` to attack ``other`` wherever they stand, read off ``verify_attack_legality`` so the permission test has one home."""
    return LegalityServiceV2.verify_attack_legality(me, other, state, ignore_readiness=True)[1] in _PERMITTED_PAIR


def sight_blocked(me: "EntityState", other: "EntityState", state: "JudgementContext") -> bool:
    """True when ``verify_attack_legality`` (readiness bypassed) refuses a blow on ``other`` from here for want of line of sight."""
    return LegalityServiceV2.verify_attack_legality(me, other, state, ignore_readiness=True)[1] is ReasonCode.LOS_OBSTRUCTED


def chosen_target(entity: "EntityState") -> Optional[int]:
    """The body the current active project chose to fight: the target of a DEFEAT_ENEMY objective, or the quarry a hunger project's step hunts. A
    finished objective gives no direction, so it names nobody."""
    strategic = entity.strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    if project is None or project.status != ProjectStatus.ACTIVE:
        return None
    objective = next((o for o in project.objectives if o.id == strategic.current_objective_id), None)
    if objective is None or not gives_direction(objective):
        return None
    if objective.kind == ObjectiveKind.DEFEAT_ENEMY:
        return _enemy_of(objective)
    return objective.target_entity_id if same_kind(project, GoalKind.HUNGER) else None


def _enemy_of(objective: ObjectiveState) -> Optional[int]:
    if objective.target_entity_id is not None:
        return objective.target_entity_id
    return int(objective.target) if objective.target is not None and objective.target.isdigit() else None
