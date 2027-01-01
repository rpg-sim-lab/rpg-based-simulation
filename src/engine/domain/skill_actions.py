from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.content.blow_settings import full_readiness
from src.content.skills import skill_row
from src.core.action_record import ActionUpdate
from src.core.enums import ReasonCode
from src.core.updates import (
    EntityUpdate,
    IdentityUpdate,
    LifecycleUpdate,
    NavigationUpdate,
    StaminaUpdate,
)
from src.engine.blow_numbers import attack_of
from src.engine.domain.combat_actions import landed_blow, wearing_armour
from src.engine.rpg_depth import StaminaService
from src.engine.swing import swing_of

if TYPE_CHECKING:
    from src.content.skills import SkillRow
    from src.core.state import EntityState


def _unusable_reason(entity: EntityState, skill: Optional[SkillRow], skill_id: str, current_tick: int) -> Optional[ReasonCode]:
    """Why the body may not use the skill at all now, or None."""
    if not skill or skill_id not in entity.identity.learned_skills:
        return ReasonCode.SKILL_NOT_LEARNED
    if current_tick < entity.identity.cooldowns.get(skill_id, 0):
        return ReasonCode.SKILL_ON_COOLDOWN
    if not StaminaService.body_can_use_skill(entity, skill.cost):
        return ReasonCode.ACTION_EXHAUSTION
    return None


class SkillActions:
    """
    Domain action handlers for skill usage.
    """

    @staticmethod
    def execute_skill(
        entity: EntityState,
        payload: Optional[Dict[str, Any]] = None,
        current_tick: int = 0,
        neighbor_view: List[tuple[int, EntityState]] = None,
        context: Any = None
    ) -> Dict[int, EntityUpdate]:
        """
        Handle the SKILL action.
        """
        from src.engine.combat import CombatResolutionSystem
        from src.engine.legality import LegalityServiceV2

        skill_id = payload.get("skill_id", "")
        target_id = payload.get("target_id")
        skill = skill_row(skill_id)

        # 1-3. Skill exists and known, off cooldown, enough stamina?
        unusable = _unusable_reason(entity, skill, skill_id, current_tick)
        if skill is None or unusable is not None:
            failed = unusable or ReasonCode.SKILL_NOT_LEARNED
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=-10.0, navigation=NavigationUpdate(failure_reason=failed))}

        target = None
        if neighbor_view:
            for eid, ent in neighbor_view:
                if eid == target_id:
                    target = ent
                    break
        if not target and context and hasattr(context, "entities"):
            target = context.entities.get(target_id)
        
        if not target:
             return {entity.id: EntityUpdate(
                 entity_id=entity.id, 
                 readiness_delta=-10.0, 
                 navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
             )}
        
        if not target.combat.alive:
             return {entity.id: EntityUpdate(
                 entity_id=entity.id, 
                 readiness_delta=-10.0, 
                 navigation=NavigationUpdate(failure_reason=ReasonCode.TARGET_INCAPACITATED)
             )}

        # 5. May it start?
        is_legal, reason = LegalityServiceV2.verify_attack_legality(entity, target, context, reach=skill.range)
        if not is_legal:
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=-10.0, navigation=NavigationUpdate(failure_reason=reason))}

        # 6. Pay, then swing; a swing of one tick lands at once
        price = EntityUpdate(
            entity_id=entity.id,
            readiness_delta=-full_readiness(),
            identity=IdentityUpdate(cooldown_updates={skill_id: current_tick + skill.cooldown}),
            stamina_update=StaminaUpdate(current_delta=-StaminaService.drain_skill(entity.stamina, skill.cost)),
        )
        record = swing_of(entity, target.id, current_tick, what=skill_id, own_share=skill.swing_share)
        if record is not None:
            return {entity.id: replace(price, action=ActionUpdate(set_record=record))}

        skill_atk = attack_of(entity, skill.category) * skill.power
        combat_up = CombatResolutionSystem.resolve_skill_usage(entity, target, context, skill_atk, skill_id=skill_id)
        return wearing_armour(landed_blow(entity, target, combat_up, context, price), target.id, combat_up)
