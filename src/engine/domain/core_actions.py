from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from src.content.blow_settings import full_readiness
from src.core.arrival import has_arrived
from src.core.busy import gathering
from src.core.enums import ReasonCode
from src.core.inventory import InventoryService
from src.core.items import food_hunger_recovery
from src.core.lodging_rules import REST_AWAKE
from src.core.models.inventory import ItemStack
from src.core.species import species_of
from src.engine.appraisal import can_eat_item, can_gather_item, refuses_body_kind
from src.engine.repair import repair_update
from src.engine.wear import wear_update
from src.core.updates import (
    BiologicalUpdate, EntityUpdate, IdentityUpdate, 
    NavigationUpdate, ResourceTransferIntent, StaminaUpdate
)

if TYPE_CHECKING:
    from src.core.state import EntityState


# SURV-06: rest never requires a building. A rough rest in place recovers this much sleep debt per REST;
# a bed only improves recovery (the inn's town service adds its own on top).


def interact_target_unavailable(state: Any, entity: EntityState, target_id: Any) -> Optional[ReasonCode]:
    """Why an INTERACT with `target_id` can never give `entity` anything now, or None: the thing is gone, or it is a resource node whose item is not for
    this body to gather or that has no charges left. What a ground item, a corpse or a chest offers is judged by the action step."""
    if state is None or target_id is None:
        return None
    node = state.resource_nodes.get(target_id)
    if node is None:
        return None if _thing_at(state, target_id) is not None else ReasonCode.SOURCE_MISSING
    if not can_gather_item(entity, node.yields_item):
        return ReasonCode.CANNOT_GATHER
    return ReasonCode.SOURCE_DEPLETED if node.remaining_charges <= 0 else None


def _thing_at(state: Any, target_id: Any) -> Optional[Any]:
    """The ground item, corpse or chest ``target_id``, or None."""
    return state.ground_items.get(target_id) or state.corpses.get(target_id) or state.chests.get(target_id)


def interact_released(entity: EntityState, state: Any, target_id: Any) -> Optional[Dict[int, EntityUpdate]]:
    """The update for an INTERACT whose node cannot yield: nothing is spent or gathered, and the typed reason ends the held task so the
    brain re-decides (pipeline_phases/actions.py) instead of the entity re-sending a no-op for hundreds of ticks. None when it can yield."""
    reason = interact_target_unavailable(state, entity, target_id)
    if reason is None:
        return None
    return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=reason))}


def start_refusal(entity: EntityState, state: Any, target_id: Any) -> Optional[ReasonCode]:
    """Why work on resource node ``target_id`` may not start (nothing is spent), or None: out of reach, or the bag cannot take its yield.
    A yield no content knows is let through, so that the enforcement phase records it."""
    node = state.resource_nodes.get(target_id) if state is not None else None
    if node is None:
        thing = _thing_at(state, target_id) if state is not None else None
        return None if thing is None or has_arrived(entity.navigation.position, thing.position) else ReasonCode.OUT_OF_RANGE
    if not has_arrived(entity.navigation.position, node.position):
        return ReasonCode.OUT_OF_RANGE
    items = [ItemStack(node.yields_item, 1)]
    if not InventoryService.can_add_items(entity.inventory, items) and not InventoryService.unknown_item_ids(items):
        return ReasonCode.INVENTORY_FULL
    return None


def interact_start(entity: EntityState, state: Any, target_id: Any) -> Dict[int, EntityUpdate]:
    """The INTERACT act: it only asks. It names why the work may not start; the action step (`pipeline_phases.body_actions`) starts it. It costs no readiness."""
    released = interact_released(entity, state, target_id)
    if released is not None:
        return released
    if entity.action is not None and gathering(entity) and entity.action.target.number == target_id:
        return {entity.id: EntityUpdate(entity_id=entity.id)}  # already started: the work goes on without another act
    refusal = start_refusal(entity, state, target_id)
    if refusal is not None:
        return {entity.id: EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=refusal))}
    return {entity.id: EntityUpdate(entity_id=entity.id)}


def carried_meal(entity: EntityState, current_tick: int) -> List[ResourceTransferIntent]:
    """One transfer that consumes the first carried food item and applies its hunger recovery, or none when nothing edible is carried."""
    for stack in entity.inventory.items:
        recovery = food_hunger_recovery(stack.item_id)
        if recovery > 0.0 and stack.quantity > 0 and can_eat_item(entity, stack.item_id):
            return [ResourceTransferIntent(
                source_id=entity.id, source_kind="CARRIED_FOOD", transfer_kind="EAT", is_group_required=False,
                items_remove=[ItemStack(item_id=stack.item_id, quantity=1)],
                biological_upd=BiologicalUpdate(hunger_delta=-recovery, last_meal_tick_set=current_tick))]
    return []


def eat_update(entity: EntityState, current_tick: int) -> EntityUpdate:
    """SURV-06: a subject holding food eats it, and the item is consumed with the meal. With none there is no meal here: the typed failure SOURCE_MISSING ends the action so
    the brain re-decides (owner decision 73: no free meal, for any kind, under either payment law). This function is inn-blind: a paid inn meal is delivered by
    `building_services.service_delta`, and `action_router._survival_action` applies this failure only when no service delivers one."""
    carried = carried_meal(entity, current_tick)
    if carried:
        return EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness(), resource_transfers=carried)
    return EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=ReasonCode.SOURCE_MISSING))


# How close (Manhattan tiles) an eater must be to a carcass to eat from it: within a stride of where its kill fell (a body is displaced a tile
# or two as it falls and the killer holds still), a little farther than the reach for looting one.
EAT_AT_CORPSE_REACH = 2.0


def corpse_meal(entity: EntityState, corpse: Any, current_tick: int) -> List[ResourceTransferIntent]:
    """One transfer that eats a unit of food from ``corpse`` where it lies (decision 44), or none when the eater is out of reach or the
    carcass holds nothing its diet can eat. The corpse id is the transfer's source id: the meal is traceable to that body."""
    if corpse is None:
        return []
    px, py = entity.navigation.position
    if abs(px - corpse.position[0]) + abs(py - corpse.position[1]) > EAT_AT_CORPSE_REACH:
        return []
    for stack in corpse.items:
        recovery = food_hunger_recovery(stack.item_id)
        if recovery > 0.0 and stack.quantity > 0 and can_eat_item(entity, stack.item_id):
            return [ResourceTransferIntent(
                source_id=corpse.id, source_kind="CORPSE_FOOD", transfer_kind="EAT", is_group_required=False,
                items_remove=[ItemStack(item_id=stack.item_id, quantity=1)],
                biological_upd=BiologicalUpdate(hunger_delta=-recovery, last_meal_tick_set=current_tick))]
    return []


def eat_at_corpse_update(entity: EntityState, corpse_id: Any, context: Any, current_tick: int) -> EntityUpdate:
    """EAT aimed at a corpse: the meal when it can be had, else a typed failure that ends the task so the brain re-decides."""
    corpse = (getattr(context, "corpses", None) or {}).get(corpse_id)
    # The kind taboos that selection reads, read again where the meal is taken, whatever route chose the corpse. A dead body no longer in state refuses nothing.
    dead = (getattr(context, "entities", None) or {}).get(getattr(corpse, "original_entity_id", None))
    meal = [] if dead is not None and refuses_body_kind(entity, species_of(dead) or None) else corpse_meal(entity, corpse, current_tick)
    if not meal:
        return EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=ReasonCode.SOURCE_MISSING if corpse is None else ReasonCode.SOURCE_DEPLETED))
    return EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness(), resource_transfers=meal)


class CoreActions:
    """
    Domain action handlers for fundamental RPG actions.
    """

    @staticmethod
    def execute_survival(
        entity: EntityState,
        action: str,
        current_tick: int
    ) -> Dict[int, EntityUpdate]:
        if action == "SLEEP":
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-full_readiness(),
                biological=BiologicalUpdate(
                    rest_pressure_delta=-10.0,
                    last_sleep_tick_set=current_tick
                )
            )}
        elif action == "EAT":
            return {entity.id: eat_update(entity, current_tick)}
        elif action == "SELL":
            # A chosen sale at a shop: the goods change hands in the town resolution (`shop_sale.plan_sale`), so the action itself is a typed
            # no-op that succeeds and ends its task like a survival action.
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
        elif action == "REST":
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                readiness_delta=0.0,
                biological=BiologicalUpdate(rest_pressure_delta=-30.0)
            )}
        elif action == REST_AWAKE:
            # Awake: no rest pressure is lowered and no sleep debt paid off. Healing and stamina accrue passively while the act is held (apply.py).
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=0.0)}
        return {entity.id: wear_update(entity)} if action == "EQUIP" else {}

    @staticmethod
    def execute_recruit(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
        target_id = payload.get("target_id")
        payout = payload.get("payout", 100)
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
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}
        
        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus
        from src.core.updates import SocialUpdate, StrategicUpdate
        
        # Evaluate offer using consolidated appraisal logic
        temp_contract = ContractState(
            id="temp_eval",
            kind=ContractKind.RECRUITMENT,
            source_id=entity.id,
            target_id=target.id,
            terms={"daily_pay": payout, "risk_level": "NORMAL"},
            status=ContractStatus.OFFERED,
            created_tick=current_tick
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(target, temp_contract, context)
        
        if status == ContractStatus.ACCEPTED:
            contract_id = f"contract_recruit_{entity.id}_{target_id}_{current_tick}"
            contract = ContractState(
                id=contract_id,
                kind=ContractKind.RECRUITMENT,
                source_id=entity.id,
                target_id=target_id,
                status=ContractStatus.ACTIVE,
                terms={"payout": payout}
            )
            
            # No gold moves on a recruitment: the payout is not a transfer until RECRUIT is wired (a conserving one, see
            # docs/mechanics/resource_conservation_contract.md). The contract is created on both sides.
            bound = StrategicUpdate(contracts_add_or_update=[contract])
            attacker_up = EntityUpdate(entity_id=entity.id, readiness_delta=-full_readiness(), strategic=bound)
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(last_offer_tick_set=current_tick),
                strategic=bound
            )
            return {entity.id: attacker_up, target_id: target_up}
        else:
            attacker_up = EntityUpdate(
                entity_id=entity.id, 
                readiness_delta=-50.0, 
                task=replace(entity.task, payload={**payload, "outcome": "FAILURE", "reason": "REJECTED"})
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(rejection_increment={entity.id: 1}, last_offer_tick_set=current_tick, tick_set=current_tick)
            )
            return {entity.id: attacker_up, target_id: target_up}

    @staticmethod
    def execute_team_up(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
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
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}

        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus
        from src.core.updates import SocialUpdate, StrategicUpdate

        temp_contract = ContractState(
            id="temp_eval",
            kind=ContractKind.TEAM_UP,
            source_id=entity.id,
            target_id=target.id,
            terms={"risk_level": payload.get("risk_level", "NORMAL")},
            status=ContractStatus.OFFERED,
            created_tick=current_tick
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(target, temp_contract, context)

        if status == ContractStatus.ACCEPTED:
            contract_id = f"contract_team_up_{entity.id}_{target_id}_{current_tick}"
            contract = ContractState(
                id=contract_id,
                kind=ContractKind.TEAM_UP,
                source_id=entity.id,
                target_id=target_id,
                status=ContractStatus.ACTIVE,
                terms={"risk_level": payload.get("risk_level", "NORMAL")}
            )

            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-full_readiness(),
                strategic=StrategicUpdate(contracts_add_or_update=[contract])
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(last_offer_tick_set=current_tick),
                strategic=StrategicUpdate(contracts_add_or_update=[contract])
            )
            return {entity.id: attacker_up, target_id: target_up}
        else:
            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-50.0,
                task=replace(entity.task, payload={**payload, "outcome": "FAILURE", "reason": status.value})
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(rejection_increment={entity.id: 1}, last_offer_tick_set=current_tick, tick_set=current_tick)
            )
            return {entity.id: attacker_up, target_id: target_up}

    @staticmethod
    def execute_trade(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
        target_id = payload.get("target_id")
        price = payload.get("price", 0)
        item_value = payload.get("item_value", price)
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
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}

        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus
        from src.core.updates import SocialUpdate, StrategicUpdate

        temp_contract = ContractState(
            id="temp_eval",
            kind=ContractKind.MERCHANT,
            source_id=entity.id,
            target_id=target.id,
            terms={"price": price, "item_value": item_value},
            status=ContractStatus.OFFERED,
            created_tick=current_tick
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(target, temp_contract, context)

        if status == ContractStatus.ACCEPTED:
            contract_id = f"contract_trade_{entity.id}_{target_id}_{current_tick}"
            contract = ContractState(
                id=contract_id,
                kind=ContractKind.MERCHANT,
                source_id=entity.id,
                target_id=target_id,
                status=ContractStatus.ACTIVE,
                terms={"price": price, "item_value": item_value}
            )

            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-full_readiness(),
                strategic=StrategicUpdate(contracts_add_or_update=[contract])
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(last_offer_tick_set=current_tick),
                strategic=StrategicUpdate(contracts_add_or_update=[contract])
            )
            return {entity.id: attacker_up, target_id: target_up}
        else:
            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-50.0,
                task=replace(entity.task, payload={**payload, "outcome": "FAILURE", "reason": status.value})
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(rejection_increment={entity.id: 1}, last_offer_tick_set=current_tick, tick_set=current_tick)
            )
            return {entity.id: attacker_up, target_id: target_up}

    @staticmethod
    def execute_allocate_ap(
        entity: EntityState,
        payload: Dict[str, Any]
    ) -> Dict[int, EntityUpdate]:
        attr_name = payload.get("attribute")
        amount = payload.get("amount", 1)
        
        if entity.identity.unspent_ap < amount:
            return {entity.id: EntityUpdate(
                entity_id=entity.id, 
                navigation=NavigationUpdate(failure_reason="INSUFFICIENT_AP")
            )}
        
        from src.core.updates import AttributeUpdate, CombatUpdate
        attr_up = AttributeUpdate()
        combat_up = CombatUpdate()
        
        if attr_name == "strength":
            attr_up = replace(attr_up, strength_delta=amount)
            combat_up = replace(combat_up, atk_delta=amount * 2)
        elif attr_name == "vitality":
            attr_up = replace(attr_up, vitality_delta=amount)
            combat_up = replace(combat_up, max_hp_delta=amount * 10, hp_delta=amount * 10)
        
        return {entity.id: EntityUpdate(
            entity_id=entity.id,
            identity=IdentityUpdate(unspent_ap_delta=-amount),
            attributes=attr_up,
            combat=combat_up
        )}

    @staticmethod
    def execute_train(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
        skill_id = payload.get("skill_id")
        if not skill_id:
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(failure_reason="MISSING_SKILL_ID")
            )}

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
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}

        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus
        from src.core.updates import SocialUpdate, StrategicUpdate

        temp_contract = ContractState(
            id="temp_eval",
            kind=ContractKind.TEACH,
            source_id=entity.id,
            target_id=target.id,
            terms={},
            status=ContractStatus.OFFERED,
            created_tick=current_tick
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(target, temp_contract, context)

        if status == ContractStatus.ACCEPTED:
            resolved_blockers = []
            for b_id, b in target.strategic.blockers.items():
                if b.kind == "capability" and b.subject == skill_id:
                    resolved_blockers.append(b_id)

            teacher_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-full_readiness()
            )
            student_up = EntityUpdate(
                entity_id=target_id,
                identity=IdentityUpdate(recipes_learned=[skill_id]),
                strategic=StrategicUpdate(blockers_remove=resolved_blockers)
            )
            return {entity.id: teacher_up, target_id: student_up}
        else:
            attacker_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-50.0,
                task=replace(entity.task, payload={**payload, "outcome": "FAILURE", "reason": status.value})
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(rejection_increment={entity.id: 1}, last_offer_tick_set=current_tick, tick_set=current_tick)
            )
            return {entity.id: attacker_up, target_id: target_up}

    @staticmethod
    def execute_propose_marriage(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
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
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}

        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus, MarriageState, MarriageStatus
        from src.core.updates import SocialUpdate, StrategicUpdate

        temp_contract = ContractState(
            id="temp_eval",
            kind=ContractKind.MARRIAGE,
            source_id=entity.id,
            target_id=target.id,
            terms={},
            status=ContractStatus.OFFERED,
            created_tick=current_tick
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(target, temp_contract, context)

        if status == ContractStatus.ACCEPTED:
            marriage_record = MarriageState(
                id=f"marriage_{entity.id}_{target_id}_{current_tick}",
                proposer_entity_id=entity.id,
                target_entity_id=target_id,
                status=MarriageStatus.ACCEPTED
            )
            proposer_up = EntityUpdate(
                entity_id=entity.id,
                strategic=StrategicUpdate(marriages_add_or_update=[marriage_record])
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                strategic=StrategicUpdate(marriages_add_or_update=[marriage_record])
            )
            return {entity.id: proposer_up, target_id: target_up}
        else:
            proposer_up = EntityUpdate(
                entity_id=entity.id,
                readiness_delta=-50.0,
                task=replace(entity.task, payload={**payload, "outcome": "FAILURE", "reason": status.value})
            )
            target_up = EntityUpdate(
                entity_id=target_id,
                social=SocialUpdate(rejection_increment={entity.id: 1}, last_offer_tick_set=current_tick, tick_set=current_tick)
            )
            return {entity.id: proposer_up, target_id: target_up}

    @staticmethod
    def execute_join_clan(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
        """
        Decides whether a join offer is ACCEPTED via appraise_contract() (the
        target Clan's leader appraises the joining entity -- same "target
        appraises source" direction as execute_propose_marriage). The durable
        membership write does NOT happen here: ActionRouter.execute_action is
        contractually locked to Dict[int, EntityUpdate], which cannot carry a
        registry-level ClanUpdate. ClanLifecyclePhase (a separate pipeline
        phase, run after action_routing) reads this handler's SUCCESS/FAILURE
        outcome -- annotated automatically onto task.payload_set by
        ActionRoutingPhase.route() -- and performs the actual ClanUpdate write.
        """
        clan_id = payload.get("clan_id")
        clan = context.clans.get(clan_id) if context and hasattr(context, "clans") else None
        if not clan or clan.dissolved_tick is not None:
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(failure_reason="TARGET_NOT_FOUND")
            )}
        if entity.id in clan.member_entity_ids:
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(failure_reason="ALREADY_MEMBER")
            )}

        leader = context.entities.get(clan.leader_entity_id) if clan.leader_entity_id is not None else None
        if leader is None:
            from src.core.enums import ReasonCode
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(failure_reason=ReasonCode.TARGET_INVALID.value)
            )}

        from src.systems.social_systems.appraisal import SocialAppraisalSystem
        from src.core.strategic import ContractState, ContractKind, ContractStatus

        temp_contract = ContractState(
            id=f"clan_join_{entity.id}_{clan_id}_{current_tick}",
            kind=ContractKind.CLAN,
            source_id=entity.id,
            target_id=leader.id,
            terms={"clan_id": clan_id},
            status=ContractStatus.OFFERED,
            created_tick=current_tick,
        )
        status, reason, _ = SocialAppraisalSystem.appraise_contract(leader, temp_contract, context)

        if status == ContractStatus.ACCEPTED:
            return {entity.id: EntityUpdate(entity_id=entity.id)}

        return {entity.id: EntityUpdate(
            entity_id=entity.id,
            navigation=NavigationUpdate(failure_reason=reason.value)
        )}

    @staticmethod
    def execute_leave_clan(
        entity: EntityState,
        payload: Dict[str, Any],
        current_tick: int,
        neighbor_view: List[tuple[int, EntityState]],
        context: Any
    ) -> Dict[int, EntityUpdate]:
        """
        No appraisal gate -- leaving a Clan is unconditional. As with
        execute_join_clan, the durable ClanUpdate write happens in
        ClanLifecyclePhase, not here.
        """
        clan_id = payload.get("clan_id")
        clan = context.clans.get(clan_id) if context and hasattr(context, "clans") else None
        if not clan or entity.id not in clan.member_entity_ids:
            return {entity.id: EntityUpdate(
                entity_id=entity.id,
                navigation=NavigationUpdate(failure_reason="NOT_A_MEMBER")
            )}

        return {entity.id: EntityUpdate(entity_id=entity.id)}

    @staticmethod
    def execute_repair(
        entity: EntityState,
        current_tick: int,
        context: Any = None
    ) -> Dict[int, EntityUpdate]:
        total_cost = 0
        repair_deltas = {}
        for slot, dur in entity.equipment.durability.items():
            if dur < 100.0:
                cost = int((100.0 - dur) * 0.5)
                total_cost += cost
                repair_deltas[slot] = 100.0
        
        if not repair_deltas:
            return {entity.id: EntityUpdate(entity_id=entity.id, readiness_delta=-10.0)}
            
        return repair_update(entity, repair_deltas, total_cost, context)

    @staticmethod
    def execute_interact(
        entity: EntityState,
        payload: Dict[str, Any], state: Any = None
    ) -> Dict[int, EntityUpdate]:
        return interact_start(entity, state, payload.get("target_id"))
