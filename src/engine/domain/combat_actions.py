from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.content.blow_settings import blow_settings, full_readiness
from src.core.updates import (
    EntityUpdate, NavigationUpdate, CombatUpdate,
    LifecycleUpdate, QuestUpdate, SocialUpdate, StaminaUpdate
)
# Module-level, not lazy like this file's own src.engine.* imports below (LegalityServiceV2,
# CombatResolutionSystem): src.domains.combat_engagement.learning_outcome only imports from
# src.core and src.domains.combat_engagement itself, neither of which imports back from
# src.engine.domain.combat_actions -- no circular-import risk, confirmed directly, unlike this
# file's own src.engine.* imports which stay lazy for that real reason.
from src.domains.combat_engagement.learning_outcome import with_fight_learning

if TYPE_CHECKING:
    from src.core.state import EntityState


def hunt_step(attacker: EntityState, target: EntityState, combat_up: CombatUpdate) -> Optional[QuestUpdate]:
    """The HUNT quest progress of a landed blow at one body: None unless it killed and a hunt of ``attacker`` matches."""
    if combat_up.alive_set is not False:
        return None
    from src.engine.quests import QuestResolutionSystem
    merged: Optional[QuestUpdate] = None
    for q_update in QuestResolutionSystem.evaluate_combat_victory(attacker, target.kind, victim_entity=target):
        merged = q_update if merged is None else merged.merge(q_update)
    return merged


def defender_update(attacker: EntityState, target: EntityState, combat_up: CombatUpdate, current_tick: int) -> EntityUpdate:
    """What a landed blow at one body does to it: damage, wound, the victim's memory of the blow, and the betrayal of a group mate.

    ``equipment`` is not set: whether the victim's armour wears is the caller's."""
    social_up = combat_up.social_upd or SocialUpdate()
    strat_up = None
    group_dissolve_upd = None
    if attacker.identity.group_id is not None and attacker.identity.group_id == target.identity.group_id:
        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        s_up, st_up = SocialAppraisalSystem.process_betrayal(target, attacker.id, salience=0.8, current_tick=current_tick)
        social_up = social_up.merge(s_up)
        strat_up = st_up if st_up.directives_add_or_update else None
        group_dissolve_upd = -1  # None/Reset
    return EntityUpdate(entity_id=target.id, combat=combat_up, wound_update=combat_up.wound_update, social=social_up,
                        strategic=strat_up, group_id_set=group_dissolve_upd)


class CombatActions:
    """
    Domain action handlers for direct combat attacks.
    """

    @staticmethod
    def execute_attack(
        entity: EntityState,
        payload: Optional[Dict[str, Any]] = None,
        current_tick: int = 0,
        neighbor_view: List[tuple[int, EntityState]] = None,
        context: Any = None
    ) -> Dict[int, EntityUpdate]:
        """
        Handle the ATTACK action.
        """
        target_id = payload.get("target_id")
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
        
        if context:
            from src.engine.legality import LegalityServiceV2
            is_legal, reason = LegalityServiceV2.verify_attack_legality(entity, target, context)
            if not is_legal:
                return {entity.id: EntityUpdate(
                    entity_id=entity.id, 
                    readiness_delta=-50.0, 
                    navigation=NavigationUpdate(failure_reason=reason)
                )}
            
            from src.engine.combat import CombatResolutionSystem
            combat_up = CombatResolutionSystem.resolve_attack(entity, target, context)
            
            # Attacker Update: Cost + Rewards
            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-full_readiness(),
                equipment=combat_up.attacker_equipment_upd,
                resource_transfers=combat_up.resource_transfers,
                quest=hunt_step(entity, target, combat_up),
            )
            defender_up = defender_update(entity, target, combat_up, current_tick)

            # Stamina drain on attack (Checklist Part 6 Section E)
            stamina_cost = blow_settings().blow_stamina_cost
            attacker_up = replace(attacker_up, stamina_update=StaminaUpdate(current_delta=-stamina_cost))

            return with_fight_learning(entity, target, {entity.id: attacker_up, target.id: defender_up}, current_tick, context)
            
        return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
