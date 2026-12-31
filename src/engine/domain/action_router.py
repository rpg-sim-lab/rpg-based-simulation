from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.content.blow_settings import full_readiness
from src.core.enums import ReasonCode
from src.core.lodging_rules import REST_AWAKE
from src.core.service_refusals import ServiceRefusal
from src.core.updates import EntityUpdate, NavigationUpdate
from src.engine.appraisal import can_use_inn_meal
from src.engine.building_services import service_building, with_service
from src.engine.domain.aoe_actions import AoeActions
from src.engine.domain.combat_actions import CombatActions
from src.engine.domain.core_actions import CoreActions, eat_at_corpse_update
from src.engine.domain.skill_actions import SkillActions
from src.engine.legality import LegalityServiceV2
from src.engine.lesson import plan_lesson
from src.engine.service_admission import refusal_reason
from src.engine.shop_purchase import plan_purchase

if TYPE_CHECKING:
    from src.core.state import EntityState

#: The acts that need no full readiness bar. The router and the action phase both read this one list.
ACTS_NEEDING_NO_BAR = ("EAT", "REST", REST_AWAKE, "SLEEP", "SELL", "WORK", "EQUIP", "BUY", "LESSON", "INTERACT")


def _survival_action(entity: EntityState, action: str, payload: Optional[Dict[str, Any]], current_tick: int, context: Any) -> Dict[int, EntityUpdate]:
    """A survival action: eating at a corpse (decision 44, the corpse id rides in the payload) or the action with its building service."""
    corpse_id = (payload or {}).get("corpse_id")
    if action == "EAT" and corpse_id is not None:
        return {entity.id: eat_at_corpse_update(entity, corpse_id, context, current_tick)}
    updates = CoreActions.execute_survival(entity, action, current_tick)
    own = updates.get(entity.id)
    if action == "EAT" and own is not None and own.navigation is not None and own.navigation.failure_reason == ReasonCode.SOURCE_MISSING:
        # Nothing carried (decision 73: no free meal, either payment law). The failure stands unless the building service delivers the paid meal, which then replaces it.
        meal_base = {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness())}
        served = with_service(meal_base, entity, action, current_tick, context)
        if served is not meal_base:
            return served
        # No meal was served. When a serving inn WAS found for a diet that eats there and refused the payment, the task carries that typed reason; otherwise (no inn in reach, or a diet
        # that cannot eat its meal) SOURCE_MISSING stands.
        serving = service_building(context, entity, "EAT") if context is not None and can_use_inn_meal(entity) else None
        refused = refusal_reason(entity, "EAT") if serving is not None else None
        if serving is None or refused is None:
            return updates
        # K2 fix B: the typed refusal is also COUNTED as a record naming the building (the payload that held its id is wiped when this reason ends the task), read by `infer_blockers`.
        return {entity.id: replace(own, navigation=replace(own.navigation, failure_reason=refused, service_refusal_add=ServiceRefusal("EAT", serving.id, int(current_tick), refused.value)))}
    return with_service(updates, entity, action, current_tick, context)


def _purchase(entity: EntityState, payload: Dict[str, Any], context: Any) -> Dict[int, EntityUpdate]:
    """One item bought at the shop the task names, which the body stands at and which serves it, or the typed reason why not."""
    shop = service_building(context, entity, "BUY") if context is not None else None
    if shop is None or shop.id != payload.get("target_id"):
        return ActionRouter._reported_no_op(entity, ReasonCode.SOURCE_MISSING)
    intent = plan_purchase(context, entity, shop, str(payload.get("item_id")), 1)
    if isinstance(intent, ReasonCode):
        return ActionRouter._reported_no_op(entity, intent)
    return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0, resource_transfers=[replace(intent, transaction_id=payload.get("transaction_id"))])}


def _lesson(entity: EntityState, payload: Dict[str, Any], context: Any) -> Dict[int, EntityUpdate]:
    """One lesson from the body the task names, or the typed reason why not."""
    if context is None:
        return ActionRouter._reported_no_op(entity, ReasonCode.SOURCE_MISSING)
    intent = plan_lesson(context, entity, int(payload.get("target_id", -1)))
    if isinstance(intent, ReasonCode):
        return ActionRouter._reported_no_op(entity, intent)
    return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0, resource_transfers=[intent])}


def _ungated_action(entity: EntityState, action: str, payload: Optional[Dict[str, Any]], current_tick: int, context: Any) -> Dict[int, EntityUpdate]:
    """An action that needs no combat readiness: work, gathering, a purchase, a lesson, else a survival action."""
    if action == "WORK":  # it only asks: the action step (`pipeline_phases.body_actions`) starts the shift, holds it and pays it
        return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
    if action == "INTERACT":
        return CoreActions.execute_interact(entity, payload, context)
    if action == "LESSON":
        return _lesson(entity, payload or {}, context)
    return _purchase(entity, payload or {}, context) if action == "BUY" else _survival_action(entity, action, payload, current_tick, context)


def _unready(entity: EntityState) -> Optional[Dict[int, EntityUpdate]]:
    """The failure update for a combat or skill action attempted without readiness, or None when the entity is ready."""
    ready, r_reason = LegalityServiceV2.verify_readiness(entity)
    if ready:
        return None
    return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=r_reason))}


class ActionRouter:
    """
    Routes action payloads to specific domain handlers.
    """

    @staticmethod
    def execute_action(
        entity: EntityState,
        payload: Optional[Dict[str, Any]] = None,
        current_tick: int = 0,
        neighbor_view: List[tuple[int, EntityState]] = None,
        context: Any = None
    ) -> Dict[int, EntityUpdate]:
        """
        Routes the action to the correct handler.
        """
        action = payload.get("action") if payload else None

        # Survival actions, work and gathering bypass combat readiness.
        if action in ACTS_NEEDING_NO_BAR:
            # A building service (bed, meal, sale) lands with its action, whichever tick the decision was made on (building_services.py).
            return _ungated_action(entity, action, payload, current_tick, context)

        # 0. Readiness Check (combat/skill actions only)
        if (unready := _unready(entity)) is not None:
            return unready

        if action == "RECRUIT":
            return CoreActions.execute_recruit(entity, payload, current_tick, neighbor_view, context)

        if action == "TEAM_UP":
            return CoreActions.execute_team_up(entity, payload, current_tick, neighbor_view, context)

        if action == "TRADE":
            return CoreActions.execute_trade(entity, payload, current_tick, neighbor_view, context)

        if action == "ALLOCATE_AP":
            return CoreActions.execute_allocate_ap(entity, payload)
            
        if action == "TRAIN":
            return CoreActions.execute_train(entity, payload, current_tick, neighbor_view, context)

        if action == "PROPOSE_MARRIAGE":
            return CoreActions.execute_propose_marriage(entity, payload, current_tick, neighbor_view, context)

        if action == "JOIN_CLAN":
            return CoreActions.execute_join_clan(entity, payload, current_tick, neighbor_view, context)

        if action == "LEAVE_CLAN":
            return CoreActions.execute_leave_clan(entity, payload, current_tick, neighbor_view, context)

        if action == "REPAIR":
            return CoreActions.execute_repair(entity, current_tick, context)
            
        if action in ("ATTACK", "SKILL") and ActionRouter._held_intent_forbids(entity, payload):
            return ActionRouter._reported_no_op(entity, ReasonCode.ACTION_NOT_THE_HELD_INTENT)

        if action == "ATTACK":
            return CombatActions.execute_attack(entity, payload, current_tick, neighbor_view, context)

        if action == "SKILL":
            return SkillActions.execute_skill(entity, payload, current_tick, neighbor_view, context)
            
        if action == "AOE_ATTACK":
            return AoeActions.execute_aoe_attack(entity, payload, current_tick, neighbor_view, context)
            
        if action == "HOLD":
            # A VANGUARD holding a chokepoint (tactical HOLD_CHOKEPOINT): the stand is the movement mode, so the action itself is a
            # typed no-op that succeeds. Nothing is spent (readiness_delta 0.0) and no failure is reported.
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}

        # An action no handler recognises can never succeed on retry: report it so the task ends.
        return ActionRouter._reported_no_op(entity, ReasonCode.UNSUPPORTED_ACTION)

    @staticmethod
    def _reported_no_op(entity: EntityState, reason: ReasonCode) -> Dict[int, EntityUpdate]:
        """A dispatched action that did nothing, REPORTED instead of returned bare.

        A bare no-op carries no failure, so the task is annotated SUCCESS and never cleared, and the scheduler
        re-dispatches the same do-nothing action every tick until the target dies (measured: one entity held ~851
        ticks). The typed reason lets pipeline_phases/actions.py's unrecoverable-failure branch end the task so the
        brain re-decides, and puts the withheld action in the rejection stream. ``readiness_delta`` stays 0.0:
        nothing was spent."""
        return {entity.id: EntityUpdate(
            entity_id=entity.id,
            readiness_delta=0.0,
            navigation=NavigationUpdate(failure_reason=reason),
        )}

    @staticmethod
    def _held_intent_forbids(entity: EntityState, payload: Optional[Dict[str, Any]]) -> bool:
        """True when the body holds an intent that does not permit attacking this payload's target. No held intent forbids nothing: a staged task and an
        old save carry none. Checked here because a held swing is re-dispatched every tick without the brain running."""
        held = entity.task.held_intent
        if held is None:
            return False
        if not held.action.permits_attack or held.subject is None:
            return True
        return (payload or {}).get("target_id") not in held.subject.ids
