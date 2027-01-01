"""The one way a body chooses a blow: the plain blow, or a blow skill it knows (TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST).

Read-only. ``known_blows`` asks nothing about a target or a tick; ``blows_ready`` asks which of them can be struck at this target when the swing lands; ``hardest_blow`` takes
a defence per sort of blow as numbers, so a caller may ask with the defences it believes an enemy has, before any enemy is in reach.
"""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.content.blow_settings import full_readiness
from src.content.body_states import skills_barred
from src.content.skills import SkillRow, active_skill
from src.core.skills import SkillCategory
from src.engine.blow_numbers import attack_of, defence_against
from src.engine.combat import CombatResolutionSystem
from src.engine.legality import LegalityServiceV2
from src.engine.rpg_depth import StaminaService
from src.engine.sleep_debt import recovery_scale as sleep_recovery_scale
from src.engine.starvation import recovery_scale
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState

_FLOAT_SLACK = 1e-9  # repeated addition of the recovery per tick may leave the sum a hair under a whole number of ticks


@dataclass(frozen=True, slots=True)
class Blow:
    """One blow a body can strike: the skill row (None: the plain blow), its attack before armour and its reach in tiles."""

    skill: SkillRow | None
    attack: float
    reach: float

    @property
    def sort(self) -> SkillCategory:
        """Physical or magical, by the skill's row; the plain blow is physical."""
        return SkillCategory.PHYSICAL if self.skill is None else self.skill.category

    def order(self) -> dict[str, str]:
        """The task words that strike this blow."""
        return {"action": "ATTACK"} if self.skill is None else {"action": "SKILL", "skill_id": self.skill.id}


def _plain_blow(entity: EntityState) -> Blow:
    return Blow(None, entity.combat.atk, entity.combat.range)


def known_blows(entity: EntityState) -> list[Blow]:
    """The plain blow and every blow skill the body knows, in skill id order."""
    blows = [_plain_blow(entity)]
    for skill_id in sorted(entity.identity.learned_skills):
        row = active_skill(skill_id)
        if row is not None:
            blows.append(Blow(row, attack_of(entity, row.category) * row.power, row.range))
    return blows


def _landing_tick(state: AuthoritativeState, entity: EntityState) -> float:
    """The tick the swing lands: this one when the body is ready, else when its readiness is back at the rate hunger and lost sleep leave it."""
    missing = full_readiness() - entity.combat.readiness
    if missing <= 0:
        return state.tick
    bio = entity.biological
    rate = entity.combat.readiness_speed * min(recovery_scale(bio.hunger), sleep_recovery_scale(bio.sleep_debt))
    return state.tick + math.ceil(missing / rate - _FLOAT_SLACK) if rate > 0 else math.inf


def blows_ready(blows: Sequence[Blow], state: AuthoritativeState, entity: EntityState, target: EntityState) -> list[Blow]:
    """Those whose own reach holds the target, that the body can afford now, and that will have rested by the tick the swing lands. A body whose state bars skills has its plain blow alone."""
    distance = manhattan_tile_distance(entity.navigation.position, target.navigation.position)
    lands = _landing_tick(state, entity)
    barred = skills_barred(entity)
    return [
        blow for blow in blows
        if LegalityServiceV2.in_attack_reach(distance, LegalityServiceV2.effective_attack_range(entity, state, blow.reach))
        and (blow.skill is None or (not barred and StaminaService.can_use_skill(entity.stamina, blow.skill.cost) and entity.identity.cooldowns.get(blow.skill.id, 0) <= lands))
    ]


def hardest_blow(blows: Sequence[Blow], defences: Mapping[SkillCategory, float]) -> Blow | None:
    """The blow that does most damage, each against the defence its sort meets; the plain blow wins a tie, then the lower skill id. None for no blow."""
    return min(blows, key=lambda b: (-CombatResolutionSystem.damage_from(b.attack, defences[b.sort]), b.skill is not None, b.skill.id if b.skill else ""), default=None)


def choose_blow(state: AuthoritativeState, entity: EntityState, target: EntityState) -> Blow | None:
    """The blow to strike ``target`` with, or None when no blow's reach holds it. A body that knows no blow skill gets its plain blow at once, whatever the distance:
    the legality check asks the reach."""
    if not any(active_skill(skill_id) for skill_id in entity.identity.learned_skills):
        return _plain_blow(entity)
    ready = blows_ready(known_blows(entity), state, entity, target)
    return hardest_blow(ready, {blow.sort: defence_against(target, blow.sort) for blow in ready})
