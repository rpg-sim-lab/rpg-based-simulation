from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.content.blow_settings import blow_settings, full_readiness
from src.content.skills import skill_row
from src.core.action_record import ActionUpdate, SwingEnd
from src.core.lodging_rules import is_lodged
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
from src.engine.blow_numbers import attack_of, ordinary_blow
from src.engine.swing import swing_of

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


def landed_blow(attacker: EntityState, target: EntityState, combat_up: CombatUpdate, context: Any, price: EntityUpdate) -> Dict[int, EntityUpdate]:
    """The updates of a blow that reached its target. ``price`` is the attacker's update so far: what it pays now, nothing when it paid at the start.
    The victim's armour is not set: a skill blow wears it (``wearing_armour``), a plain one does not (TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR)."""
    attacker_up = replace(price, equipment=combat_up.attacker_equipment_upd, resource_transfers=combat_up.resource_transfers,
                          quest=hunt_step(attacker, target, combat_up))
    defender_up = defender_update(attacker, target, combat_up, context.tick)
    updates = with_fight_learning(attacker, target, {attacker.id: attacker_up, target.id: defender_up}, context.tick, context)
    if combat_up.alive_set is not False:
        return updates
    from src.engine.known_places import with_own_kill  # noqa: PLC0415  # lazy, as this file's other engine imports
    return {**updates, attacker.id: with_own_kill(attacker, target, updates[attacker.id], context.tick)}


def wearing_armour(updates: Dict[int, EntityUpdate], target_id: int, combat_up: CombatUpdate) -> Dict[int, EntityUpdate]:
    """``updates`` with the wear of the victim's armour."""
    return {**updates, target_id: replace(updates[target_id], equipment=combat_up.equipment_upd)}


def land_swing(attacker: EntityState, target: Optional[EntityState], skill_id: str, context: Any) -> Tuple[SwingEnd, Dict[int, EntityUpdate]]:
    """The end of a swing, with both bodies as they are now: how it ended and what it does, nothing when it is lost (the price stays paid). ``skill_id`` is what the swing's record names:
    a skill, the row of the normal attack it began with, or nothing."""
    if target is None:
        return SwingEnd.TARGET_GONE, {}
    if not (target.combat.alive and target.lifecycle.active):
        return SwingEnd.TARGET_DEAD, {}
    if is_lodged(target):
        return SwingEnd.TARGET_INSIDE, {}
    from src.engine.combat import CombatResolutionSystem

    skill = skill_row(skill_id) if skill_id else None
    skill_atk = None if skill is None else attack_of(attacker, skill.category) * skill.power
    combat_up = CombatResolutionSystem.land_blow(attacker, target, context, skill_atk, what=skill_id)
    updates = landed_blow(attacker, target, combat_up, context, EntityUpdate(entity_id=attacker.id))
    return SwingEnd.LANDED, updates if skill is None else wearing_armour(updates, target.id, combat_up)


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

            # Paid at the start of the swing; the stamina drain on attack is Checklist Part 6 Section E
            price = EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness(),
                                 stamina_update=StaminaUpdate(current_delta=-blow_settings().blow_stamina_cost))
            record = swing_of(entity, target.id, current_tick, what=ordinary_blow(entity).row_id)
            if record is not None:
                return {entity.id: replace(price, action=ActionUpdate(set_record=record))}

            combat_up = CombatResolutionSystem.resolve_attack(entity, target, context)
            return landed_blow(entity, target, combat_up, context, price)
            
        return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
