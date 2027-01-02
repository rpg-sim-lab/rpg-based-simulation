# Compliance IDs: COMBAT-066, DATA-004, DATA-005, DATA-006, DATA-007, DATA-008, DATA-049, DATA-063, DATA-080, DATA-094, DATA-098, DATA-104, DATA-106, DATA-107, DATA-108, DATA-111, ECON-003, ECON-200, ECON-201, INFRA-052, INFRA-055, INFRA-058, INFRA-072, INFRA-091, INFRA-107, INFRA-114, INFRA-115, INFRA-116, INFRA-120, INFRA-123, PROG-044, PROG-133, RES-001, RES-002, RES-003, RES-004, RES-005, RES-006, RES-008, RES-010, RES-013, RES-019, RES-020, RES-029, RES-036, RES-037, RES-038, RES-039, RES-040, RES-041, RES-042, RES-043, RES-044, RES-047, RES-048, RES-049, RES-050, RES-053, RES-055, RES-056, RES-057, RES-058, RES-059, RES-061, RES-064, RES-068, RES-069, RES-070, RES-071, RES-072, RES-073, RES-074, RES-075, RES-076, RES-077, RES-078, RES-079, RES-080, RES-081, RES-082, RES-083, RES-084, RES-088, RES-089, RES-090, RES-091, RES-092, RES-093, RES-094, RES-095, RES-096, RES-097, RES-098, RES-099, RES-100, RES-101, RES-102, RES-103, RES-104, RES-105, RES-106, RES-107, RES-108, RES-109, RES-110, RES-111, RES-112, RES-113, RES-114, RES-115, RES-116, RES-117, RES-118, RES-119, RES-200, RES-201, SOC-026, STRAT-011, STRAT-104, STRAT-172, STRAT-173, STRAT-174, STRAT-175, WORLD-164
# Compliance IDs: TOWN-011
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from src.core.models.world_records import OwedRecord
from src.core.treasury import TreasuryTransfer, can_pay
from src.core.enums import ReasonCode
from src.core.health_rule import losses_of
from src.core.inventory import InventoryService, remove_stacks, what_fits
from src.core.quests import QuestStatus
from src.core.updates import (
    AttributeUpdate,
    BiologicalUpdate,
    BuildingUpdate,
    CombatUpdate,
    EquipmentUpdate,
    IdentityUpdate,
    InventoryUpdate,
    QuestUpdate,
    ResourceNodeUpdate,
    RewardUpdate,
    StrategicUpdate,
)

if TYPE_CHECKING:
    from src.core.state import (
        AuthoritativeState,
        CorpseState,
        EntityState,
        InventoryComponent,
        ItemStack,
    )
    from src.core.updates import ResourceTransferIntent

@dataclass(frozen=True, slots=True)
class SourceDebit:
    """What a transfer takes from another entity's own inventory (an inheritance), applied with the receipt or not at all."""
    entity_id: int
    inventory_update: InventoryUpdate


@dataclass(frozen=True, slots=True)
class TransactionResult:
    """Outcome of a resource transfer resolution."""
    accepted: bool
    inventory_update: Optional[InventoryUpdate] = None
    node_update: Optional[ResourceNodeUpdate] = None
    identity_update: Optional[IdentityUpdate] = None
    biological_update: Optional[BiologicalUpdate] = None
    attributes_update: Optional[AttributeUpdate] = None
    combat_update: Optional[CombatUpdate] = None
    strategic_update: Optional[StrategicUpdate] = None
    equipment_update: Optional[EquipmentUpdate] = None
    reward_update: Optional[RewardUpdate] = None
    quest_update: Optional[QuestUpdate] = None
    home_storage_update: Optional[InventoryUpdate] = None
    building_update: Optional[BuildingUpdate] = None
    ground_item_remove: Optional[int] = None
    corpse_remove: Optional[int] = None
    corpse_update: Optional[CorpseState] = None
    source_debit: Optional[SourceDebit] = None
    treasury_update: Optional[TreasuryTransfer] = None
    owed: Optional[Any] = None  # an OwedRecord: the coin a short treasury could not pay now and owes instead
    readiness_update: Optional[float] = None  # a paid service's readiness: applied only when the transfer is accepted
    reason: ReasonCode = ReasonCode.UNKNOWN
    payee_missing: Optional[bool] = None  # True only when a priced service had no payee (no building source, no treasury named): nothing was debited; observability counts it (not durable)

def _tax_credit(intent: ResourceTransferIntent) -> Optional[TreasuryTransfer]:
    """The share of a sale's or a wage's proceeds that goes to the treasury of the faction holding the place (the intent names it)."""
    if intent.treasury_faction is None or intent.treasury_gold <= 0:
        return None
    return TreasuryTransfer(faction=intent.treasury_faction, gold_delta=min(intent.treasury_gold, intent.gold_delta))


def _pending(building_pending: Optional[Dict[int, Any]], building_id: int) -> Any:
    """What this tick's accepted transactions have already staged on a building (the economy loop's running ``new_building_updates``), or None."""
    return building_pending.get(building_id) if building_pending else None


def _purse_now(building: Any, building_pending: Optional[Dict[int, Any]]) -> int:
    """The building's coin as this tick stands so far: its start-of-tick purse plus what accepted transactions already staged. Every debit of a
    purse reads this, not the start-of-tick balance, so a second transaction in one tick cannot spend coin a first one already took."""
    staged = _pending(building_pending, building.id)
    return int(building.inventory.gold + (staged.inventory.gold_delta if staged is not None and staged.inventory else 0))


def _stock_now(building: Any, item_id: str, building_pending: Optional[Dict[int, Any]]) -> int:
    """Units of `item_id` the building holds as this tick stands so far (start-of-tick stock plus what accepted transactions already staged)."""
    have = sum(s.quantity for s in building.inventory.items if s.item_id == item_id)
    staged = _pending(building_pending, building.id)
    if staged is not None and staged.inventory:
        have += sum(s.quantity for s in staged.inventory.items_add if s.item_id == item_id) - sum(s.quantity for s in staged.inventory.items_remove if s.item_id == item_id)
    return int(have)


def _shelves_now(building: Any, building_pending: Optional[Dict[int, Any]]) -> InventoryComponent:
    """The building's inventory as this tick stands so far, so a second sale of one tick sees what the first one already put on the shelves."""
    staged = _pending(building_pending, building.id)
    return building.inventory if staged is None or staged.inventory is None else InventoryService.apply_update(building.inventory, staged.inventory)


def _storage_now(state: Any, storage_id: int, home_storage_pending: Optional[Dict[int, InventoryUpdate]]) -> InventoryComponent:
    """A home storage as this tick stands so far (start-of-tick goods plus what accepted transfers already put in or took out): both the withdrawal's
    stock check and the deposit's room check read it."""
    from src.core.state import InventoryComponent
    storage = state.home_storage.get(storage_id) or InventoryComponent(max_slots=32, max_weight=200.0)
    staged = _pending(home_storage_pending, storage_id)
    return storage if staged is None else InventoryService.apply_update(storage, staged)


def _shifts_done_now(building: Any, building_pending: Optional[Dict[int, Any]]) -> int:
    """Maintenance shifts counted this period as this tick stands so far (a staged period reset first, then the staged shifts)."""
    staged = _pending(building_pending, building.id)
    if staged is None:
        return int(building.maintenance_shifts_done)
    base = staged.maintenance_shifts_done_set if staged.maintenance_shifts_done_set is not None else building.maintenance_shifts_done
    return int(base + staged.maintenance_shifts_done_delta)


def _wage_result(state: Any, intent: ResourceTransferIntent, treasury_pending: Optional[Dict[str, float]] = None,
                 building_pending: Optional[Dict[int, Any]] = None) -> TransactionResult:
    """EXCH-02: a wage is a transfer from the employer's own purse. A short purse pays nothing (the worker is unpaid, no coin appears), unless the
    intent says the owning treasury funds a shortfall (``treasury_pays``, a maintenance shift, ruling 66): then the treasury tops the purse up by
    exactly the shortfall first, and the treasury's net change (the top-up less any tax share) is one typed transfer. A maintenance shift is counted
    on the building in the same transfer and is refused once the building has had the shifts it needs this period. The purse, the treasury and the
    shift count are all read as this tick stands so far (``building_pending``, ``treasury_pending``), so wages granted earlier in the tick are spent."""
    employer = state.buildings.get(intent.source_id)
    if employer is None or not employer.functional:
        return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)
    if intent.gold_delta <= 0:
        return TransactionResult(accepted=False, reason=ReasonCode.LIQUIDITY_EXHAUSTED)
    if intent.maintenance_shift and _shifts_done_now(employer, building_pending) >= employer.maintenance_shifts_needed:
        return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)  # the period's maintenance is done: no more shifts are counted or paid
    shortfall = max(0, intent.gold_delta - _purse_now(employer, building_pending))
    faction = intent.treasury_faction
    if shortfall > 0 and not (intent.treasury_pays and faction is not None and can_pay(state.global_resources, faction, shortfall, treasury_pending)):
        return TransactionResult(accepted=False, reason=ReasonCode.LIQUIDITY_EXHAUSTED)
    tax = _tax_credit(intent)
    net = (tax.gold_delta if tax else 0) - shortfall
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(gold_delta=intent.gold_delta - (tax.gold_delta if tax else 0)),
        building_update=BuildingUpdate(building_id=employer.id, inventory=InventoryUpdate(gold_delta=shortfall - intent.gold_delta),
                                       maintenance_shifts_done_delta=1 if intent.maintenance_shift else 0),
        treasury_update=TreasuryTransfer(faction=faction, gold_delta=net) if net and faction is not None else None)


def _service_credit(state: Any, intent: ResourceTransferIntent, price: int) -> Optional[Any]:
    """The building's purse receives what a bought service costs (EXCH-02: every coin is some purse's coin). A service whose source is a
    building id (a bed, a meal at an inn or home) pays that building; a fee, a tax or a purchase with a named source is a sink as before."""
    if not isinstance(intent.source_id, int) or price <= 0 or intent.source_id not in state.buildings:
        return None
    return BuildingUpdate(building_id=intent.source_id, inventory=InventoryUpdate(gold_delta=price))


def _inherit_result(state: Any, intent: ResourceTransferIntent, bag: InventoryComponent, heir: Any, entity_pending: Optional[Dict[int, Any]] = None) -> TransactionResult:
    """EXCH-02: what the dead entity holds after this tick's own trades (`entity_pending`, the pending updates) moves to its heir, once: the coin, and as much of each stack as fits `bag`, the heir's bag
    with this tick's earlier transfers in it. The dead entity is debited with exactly the heir's receipt, so the rest stays on the body. A heir that this tick's updates leave dead takes nothing."""
    dead = state.entities.get(intent.source_id) if isinstance(intent.source_id, int) else None
    if dead is None or _left_dead(heir, entity_pending.get(heir.id) if entity_pending else None):
        return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)
    held = InventoryService.held_after(dead.inventory, entity_pending.get(dead.id) if entity_pending else None)
    for item in intent.items_add:
        if sum(s.quantity for s in held.items if s.item_id == item.item_id) < item.quantity:
            return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
    if intent.gold_delta < 0 or held.gold < intent.gold_delta:
        return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
    taken = what_fits(bag, intent.items_add)
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(items_add=taken, gold_delta=intent.gold_delta),
        source_debit=SourceDebit(entity_id=dead.id, inventory_update=InventoryUpdate(items_remove=taken, gold_delta=-intent.gold_delta)))


def _left_dead(entity: Any, pending: Any) -> bool:
    """Whether the body is dead once this tick's pending update is applied (Bible ch01: losses that reach its health leave none)."""
    combat = pending.combat if pending is not None else None
    return not entity.combat.alive or (combat is not None and (combat.alive_set is False or losses_of(combat) >= entity.combat.hp))


def _carried_food_result(intent: ResourceTransferIntent, inventory: InventoryComponent) -> TransactionResult:
    """Eating what the subject carries: the item is consumed together with the meal, or nothing happens."""
    for item in intent.items_remove:
        if sum(s.quantity for s in inventory.items if s.item_id == item.item_id) < item.quantity:
            return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
    return TransactionResult(accepted=True, inventory_update=InventoryUpdate(items_remove=intent.items_remove), **_carried_effects(intent))


def _carried_effects(intent: ResourceTransferIntent) -> Dict[str, Any]:
    """Every typed effect the intent carries, as ``TransactionResult`` fields: what lands on the body when the transfer is accepted."""
    return dict(
        identity_update=intent.identity_upd, biological_update=intent.biological_upd, attributes_update=intent.attributes_upd,
        combat_update=intent.combat_upd, strategic_update=intent.strategic_upd, equipment_update=intent.equipment_upd, reward_update=intent.reward_upd,
        readiness_update=intent.readiness_delta or None)


def _corpse_now(state: Any, corpse_id: int, reservations: Optional[Dict[Any, int]], corpses_pending: Optional[List[Any]]) -> Tuple[Optional[Any], Optional[ReasonCode]]:
    """The corpse as this tick has left it, or None and why. A body another transfer of this tick ate from or looted in part is read as that left it; one taken whole is locked."""
    corpse = next((c for c in corpses_pending or () if c.id == corpse_id), None)
    if corpse is not None:
        return corpse, None
    corpse = state.corpses.get(corpse_id)
    if corpse is None:
        return None, ReasonCode.SOURCE_MISSING
    if reservations and reservations.get(("CORPSE", corpse_id), 0) > 0:
        return None, ReasonCode.TARGET_LOCKED
    return corpse, None


def _corpse_food_result(
    state: AuthoritativeState, intent: ResourceTransferIntent, reservations: Optional[Dict[Any, int]],
    corpses_pending: Optional[List[Any]] = None
) -> TransactionResult:
    """Eating AT a corpse (decision 44): the meat leaves the carcass together with the meal, or nothing happens. The corpse id is the
    source id, so every meal is traceable to the body it came from. The corpse stays (possibly empty) until it decays."""
    corpse, refused = _corpse_now(state, int(intent.source_id), reservations, corpses_pending)
    if corpse is None:
        return TransactionResult(accepted=False, reason=refused or ReasonCode.SOURCE_MISSING)
    remaining = list(corpse.items)
    for item in intent.items_remove:
        left = item.quantity
        for index, stack in enumerate(remaining):
            if stack.item_id == item.item_id and left > 0:
                taken = min(stack.quantity, left)
                left -= taken
                remaining[index] = replace(stack, quantity=stack.quantity - taken)
        if left > 0:
            return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
    remaining = [stack for stack in remaining if stack.quantity > 0]
    return TransactionResult(
        accepted=True, corpse_update=replace(corpse, items=remaining), **_carried_effects(intent))


def _used_up_result(
    state: AuthoritativeState, intent: ResourceTransferIntent, inventory: InventoryComponent, reservations: Optional[Dict[Any, int]],
    corpses_pending: Optional[List[Any]] = None
) -> TransactionResult:
    """Something used up for what it gives: food the subject carries, food at a corpse (decision 44), or a carried repair kit, which mends only as it is used up."""
    if intent.source_kind == "CORPSE_FOOD":
        return _corpse_food_result(state, intent, reservations, corpses_pending)
    return _carried_food_result(intent, inventory)


def _corpse_result(state: Any, intent: ResourceTransferIntent, bag: InventoryComponent, reservations: Optional[Dict[Any, int]],
                   corpses_pending: Optional[List[Any]] = None) -> TransactionResult:
    """A CORPSE transfer: the looter takes the smallest of what the body holds by now, what it asked for and what fits its bag as it is by now; the body's
    coin moves with it, and the rest stays on the body, which keeps its decay tick. A body with nothing left is removed."""
    # A body another transfer of this tick ate from or looted in part is read as that left it; one taken whole is locked.
    corpse = next((c for c in corpses_pending or () if c.id == intent.source_id), None)
    if corpse is None:
        corpse = state.corpses.get(intent.source_id)
        if not corpse:
            return TransactionResult(accepted=False, reason=ReasonCode.SOURCE_MISSING)
        if reservations and reservations.get(("CORPSE", intent.source_id), 0) > 0:
            return TransactionResult(accepted=False, reason=ReasonCode.TARGET_LOCKED)

    held: Dict[str, int] = {}
    for stack in corpse.items:
        held[stack.item_id] = held.get(stack.item_id, 0) + stack.quantity
    wanted: List[ItemStack] = []
    for stack in intent.items_add:
        quantity = min(stack.quantity, held.get(stack.item_id, 0))
        held[stack.item_id] = held.get(stack.item_id, 0) - quantity
        if quantity > 0:
            wanted.append(replace(stack, quantity=quantity))
    taken = what_fits(bag, wanted)
    # The body's coin is the body's own (EXCH-02): the looter takes what the corpse holds, whatever the intent says.
    if not taken and corpse.gold <= 0 and intent.items_add:
        return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL if wanted else ReasonCode.SOURCE_DEPLETED)
    kept = remove_stacks(list(corpse.items), taken)
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(items_add=taken, gold_delta=corpse.gold),
        corpse_remove=None if kept else corpse.id,
        corpse_update=replace(corpse, items=kept, gold=0) if kept else None,
    )


def _reward_result(intent: ResourceTransferIntent, inventory_full: bool, reservations: Optional[Dict[Any, int]]) -> TransactionResult:
    """A COMBAT or QUEST grant. A quest accounts for in-tick reservations first (P0.2); both grant XP/gold only if the items fit
    (Progression Rule: if it has items, it must fit)."""
    is_quest = intent.source_kind == "QUEST"
    if is_quest and reservations and reservations.get(("QUEST", intent.source_id), 0) > 0:
        return TransactionResult(accepted=False, reason=ReasonCode.TARGET_LOCKED)
    if intent.items_add and inventory_full:
        return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL)
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(items_add=intent.items_add, gold_delta=intent.gold_delta),
        identity_update=IdentityUpdate(evolution_points_delta=intent.xp_reward),
        reward_update=intent.reward_upd,
        quest_update=QuestUpdate(quest_id=str(intent.source_id), status_set=QuestStatus.REWARDED) if is_quest else None,
    )


def _fund_reward(result: TransactionResult, intent: ResourceTransferIntent, state: Any, entity: Any,
                 treasury_pending: Optional[Dict[str, float]]) -> TransactionResult:
    """EXCH-02, decision 38: a reward whose coin is funded by a treasury is paid from it when it holds the coin; a short treasury grants the rest of
    the reward and OWES the coin (an OwedRecord, paid oldest first). A reward with no treasury named is left as it was."""
    gold = intent.gold_delta
    if not (result.accepted and intent.treasury_pays and intent.treasury_faction is not None and gold > 0):
        return result
    if can_pay(state.global_resources, intent.treasury_faction, gold, treasury_pending):
        return replace(result, treasury_update=TreasuryTransfer(faction=intent.treasury_faction, gold_delta=-int(gold)))
    owed = OwedRecord(id=f"owed:{intent.source_id}:{entity.id}", creditor_id=entity.id, debtor_faction=intent.treasury_faction,
                      amount=int(gold), posted_tick=state.tick, reason=f"{intent.source_kind}_REWARD")
    unpaid = InventoryUpdate(items_add=intent.items_add)  # the items and experience are granted; only the coin is owed
    return replace(result, inventory_update=unpaid, owed=owed)


def _lesson_result(intent: ResourceTransferIntent, inventory: InventoryComponent) -> TransactionResult:
    """A lesson: the student pays the teacher and gains the experience the intent carries, or nothing happens. The amount was fixed when the lesson was planned."""
    if inventory.gold < intent.gold_cost:
        return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_GOLD)
    # A positive gold_delta CREDITS the teacher: `_apply_source_debits` passes its negation to `InventoryUpdate.taking`.
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(gold_delta=-intent.gold_cost),
        source_debit=SourceDebit(entity_id=int(intent.source_id), inventory_update=InventoryUpdate(gold_delta=intent.gold_cost)),
        reward_update=intent.reward_upd)


def _paid_work_result(state: Any, intent: ResourceTransferIntent, inventory: InventoryComponent, treasury_pending: Optional[Dict[str, float]],
                      building_pending: Optional[Dict[int, Any]]) -> TransactionResult:
    """Coin for work done: a shift's wage, or a lesson's price."""
    if intent.source_kind == "LESSON":
        return _lesson_result(intent, inventory)
    return _wage_result(state, intent, treasury_pending, building_pending)


def _shop_sell_result(state: Any, intent: ResourceTransferIntent, target_inventory: InventoryComponent,
                      building_pending: Optional[Dict[int, Any]] = None) -> TransactionResult:
    """A sale at a shop (RPG-ECON-201): the shop pays the full price out of its own purse; the seller receives it minus the place holder's share."""
    building = state.buildings.get(intent.source_id)
    if not building or not building.functional:
        return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)
    if _purse_now(building, building_pending) < intent.gold_delta:
        return TransactionResult(accepted=False, reason=ReasonCode.LIQUIDITY_EXHAUSTED)
    if not InventoryService.can_add_items(_shelves_now(building, building_pending), intent.items_remove):
        return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_CAPACITY)
    for item in intent.items_remove:
        if sum(s.quantity for s in target_inventory.items if s.item_id == item.item_id) < item.quantity:
            return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
    tax = _tax_credit(intent)
    return TransactionResult(
        accepted=True,
        inventory_update=InventoryUpdate(items_remove=intent.items_remove, gold_delta=intent.gold_delta - (tax.gold_delta if tax else 0)),
        building_update=BuildingUpdate(building_id=intent.source_id, inventory=InventoryUpdate(items_add=intent.items_remove, gold_delta=-intent.gold_delta)),
        treasury_update=tax)


def service_price(intent: ResourceTransferIntent) -> int:
    """What a priced service costs: its ``gold_cost`` plus the coin its ``gold_delta`` takes. A repair or a fee prices through ``gold_cost``; a bed and an inn meal price through ``gold_cost`` under
    the ATOMIC payment law (refused when the purse is short) and through a negative ``gold_delta`` under CLAMP (charged as far as the purse reaches): `service_admission.price_fields` puts the price where the
    law says. The ONE definition: the affordability check and the flows both read it, so the debit and the credit cannot disagree."""
    return max(0, intent.gold_cost - intent.gold_delta)


def is_no_payee(state: Any, intent: ResourceTransferIntent) -> bool:
    """True when a priced service or fee has nobody to pay: its source is not a building of the world and it names no treasury. The one predicate `_service_result` and the engine's
    count of such services both read."""
    names_a_building = isinstance(intent.source_id, int) and intent.source_id in state.buildings
    return not names_a_building and intent.treasury_faction is None


class PayeeMissingCounts:
    """A count of priced services that named no payee (`is_no_payee`; EXCH-02, TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN). OBSERVABILITY ONLY, never durable state.

    The resolver debits nothing for such a service, so it goes ahead without a charge; the applied update no longer carries the resolved intents, so the engine counts each one when it
    commits it. Written ONLY by `src.engine.economy.ResourceTransactionSystem._note_effects` (`note`, on the commit path: a group trial passes no intent); read and reset ONLY by
    `src.observability.run_ledger.RunLedger` (`counts`, `reset`), which carries it in the closing tally. Nothing in the simulation reads it, so the state hash cannot depend on it (tests pin
    both). It lives in this core module because the layer contract allows engine -> core and observability -> core, not engine -> observability. Keys are "<source_kind>|<transfer_kind>"."""

    _counts: Dict[str, int] = {}

    @classmethod
    def note(cls, source_kind: str, transfer_kind: str) -> None:
        """Count one committed priced service that named no payee."""
        key = f"{source_kind}|{transfer_kind}"
        cls._counts[key] = cls._counts.get(key, 0) + 1

    @classmethod
    def counts(cls) -> Dict[str, int]:
        """A copy of the counts, keys sorted."""
        return dict(sorted(cls._counts.items()))

    @classmethod
    def reset(cls) -> None:
        """Clear the counts (run start, and test teardown)."""
        cls._counts = {}


def _service_result(state: Any, intent: ResourceTransferIntent, target_inventory: InventoryComponent) -> TransactionResult:
    """A paid service or fee. The payee is the service building's purse, else the treasury the intent names, else (an unnamed payee) nobody. What the payer is debited is exactly what the
    payee receives (EXCH-02: every coin is some purse's coin): ``paid`` = the price, as far as the payer's purse (the running inventory at resolve time) reaches, and with no payee nothing is
    debited at all, so the service goes ahead without a charge. The debit never leans on the apply-time clamp at 0 (a same-tick arrival would hide a debit the credit never matched)."""
    if target_inventory.gold < intent.gold_cost:
        return TransactionResult(accepted=False, reason=ReasonCode.ACTION_EXHAUSTION)
    price = service_price(intent)
    holder = intent.treasury_faction
    no_payee = is_no_payee(state, intent)
    if no_payee and intent.requires_payee:
        return TransactionResult(accepted=False, reason=ReasonCode.PAYEE_MISSING)  # ATOMIC: the full price to somebody, or no service (no debit, no relief)
    paid = 0 if no_payee else min(target_inventory.gold, price)  # no payee: nothing is debited
    credit = _service_credit(state, intent, paid)
    to_treasury = credit is None and holder is not None and paid > 0
    return TransactionResult(
        accepted=True,
        building_update=credit,
        treasury_update=TreasuryTransfer(faction=holder, gold_delta=int(paid)) if holder is not None and to_treasury else None,
        inventory_update=InventoryUpdate(items_add=intent.items_add, gold_delta=-paid),
        payee_missing=True if (no_payee and price > 0) else None,
        **_carried_effects(intent))


class ResourceTransactionResolver:
    """
    Authoritative layer for resolving resource transfer intents.
    Enforces the "Atomic Conservation Law": Source depletion and destination 
    receipt must happen together or not at all.
    VERIFIED v2: atomic_conservation_law
    """

    @staticmethod
    def resolve(
        state: AuthoritativeState, 
        entity: EntityState, 
        intent: ResourceTransferIntent,
        inventory_override: Optional[InventoryComponent] = None,
        node_overrides: Optional[Dict[int, ResourceNodeUpdate]] = None,
        reservations: Optional[Dict[tuple[str, str|int], int]] = None,
        treasury_pending: Optional[Dict[str, float]] = None,
        building_pending: Optional[Dict[int, Any]] = None,
        entity_pending: Optional[Dict[int, Any]] = None,
        corpses_pending: Optional[List[Any]] = None,
        home_storage_pending: Optional[Dict[int, InventoryUpdate]] = None
    ) -> TransactionResult:
        """
        Validates an intent and produces the necessary updates.
        """
        # Phase E5.3: Exactly-Once Idempotency check
        # Law: A transaction with a specific ID must only succeed once across simulation time.
        if intent.transaction_id and intent.transaction_id in state.processed_transaction_ids:
            return TransactionResult(accepted=False, reason=ReasonCode.IDEMPOTENCY_VIOLATION)

        target_inventory = inventory_override if inventory_override is not None else entity.inventory
        
        # 1. Destination Capacity Check (Phase 8: Account for removals)
        # VERIFIED v2: inventory_slots_and_weight
        # Logic ID: TOWN-011 (Loot/harvest abort because of inventory pressure)
        # VERIFIED v2: loot_abort_slot_pressure
        # VERIFIED v2: loot_abort_weight_pressure
        # RPG-RES-003, RPG-RES-004, RPG-RES-005, RPG-RES-201
        inventory_full = not InventoryService.can_add_items_with_removals(target_inventory, intent.items_add, intent.items_remove)
        
        # 2. Source/Cost Validation & Update Computation
        if intent.source_kind == "NODE":
            if inventory_full:
                 return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL)
            node = state.resource_nodes.get(intent.source_id)
            if not node:
                return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)
            
            # Milestone 13 Fix: Account for sliding updates in the same tick
            remaining = node.remaining_charges
            if node_overrides and intent.source_id in node_overrides:
                remaining += node_overrides[intent.source_id].charges_delta

            # No NODE reservation: node_overrides' charges_delta already counts every accepted harvest and
            # every earlier node change this tick; subtracting a reservation as well counted one harvest twice.
            if remaining <= 0:
                return TransactionResult(accepted=False, reason=ReasonCode.SOURCE_DEPLETED)
            
            delta = -node.remaining_charges if node.kind == "LOOT" else -1
            return TransactionResult(
                accepted=True,
                inventory_update=InventoryUpdate(items_add=intent.items_add),
                node_update=ResourceNodeUpdate(node_id=intent.source_id, charges_delta=delta)
            )
            # VERIFIED v2: loot_harvest_side_effects

        elif intent.source_kind == "GROUND_ITEM":
            if inventory_full and intent.items_add:
                 return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL)
            ground_item = state.ground_items.get(intent.source_id)
            if not ground_item:
                return TransactionResult(accepted=False, reason=ReasonCode.SOURCE_MISSING)
            
            # P0.2 Refinement: Account for in-tick reservations
            if reservations and reservations.get(("GROUND_ITEM", intent.source_id), 0) > 0:
                return TransactionResult(accepted=False, reason=ReasonCode.TARGET_LOCKED)
            
            return TransactionResult(
                accepted=True,
                inventory_update=InventoryUpdate(items_add=intent.items_add, gold_delta=ground_item.gold),
                ground_item_remove=intent.source_id
            )

        elif intent.source_kind == "CORPSE":
            return _corpse_result(state, intent, target_inventory, reservations, corpses_pending)

        elif intent.source_kind == "CRAFTING":
            # RPG-RES-200: Conversion must account for removals
            if inventory_full:
                 return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL)
            # RPG-ECON-008
            if target_inventory.gold < intent.gold_cost:
                return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_GOLD)
            
            for mat in intent.items_remove:
                have = sum(s.quantity for s in target_inventory.items if s.item_id == mat.item_id)
                if have < mat.quantity:
                    return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_RESOURCES)
            
            return TransactionResult(
                accepted=True,
                inventory_update=InventoryUpdate(
                    items_add=intent.items_add,
                    items_remove=intent.items_remove,
                    gold_delta=-intent.gold_cost
                )
            )

        elif intent.source_kind == "SHOP_BUY":
            # RPG-RES-119, RPG-ECON-200
            if inventory_full:
                 return TransactionResult(accepted=False, reason=ReasonCode.INVENTORY_FULL)
            
            building = state.buildings.get(intent.source_id)
            if not building or not building.functional:
                return TransactionResult(accepted=False, reason=ReasonCode.TARGET_INVALID)

            # 1. Capacity/Stock Check
            # RPG-ECON-200
            for item in intent.items_add:
                if _stock_now(building, item.item_id, building_pending) < item.quantity:
                    return TransactionResult(accepted=False, reason=ReasonCode.OUT_OF_STOCK)
            
            # 2. Gold Check
            # RPG-ECON-004, RPG-ECON-200
            if target_inventory.gold < intent.gold_cost:
                return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_GOLD)
            
            return TransactionResult(
                accepted=True,
                inventory_update=InventoryUpdate(
                    items_add=intent.items_add,
                    gold_delta=-intent.gold_cost
                ),
                building_update=BuildingUpdate(
                    building_id=intent.source_id,
                    inventory=InventoryUpdate(
                        items_remove=intent.items_add,
                        gold_delta=intent.gold_cost
                    )
                )
            )

        elif intent.source_kind == "SHOP_SELL":
            return _shop_sell_result(state, intent, target_inventory, building_pending)

        elif intent.source_kind in ("WAGE", "LESSON"):
            return _paid_work_result(state, intent, target_inventory, treasury_pending, building_pending)

        elif intent.source_kind == "INHERIT":
            return _inherit_result(state, intent, target_inventory, entity, entity_pending)

        elif intent.source_kind in ("COMBAT", "QUEST"):
            return _fund_reward(_reward_result(intent, inventory_full, reservations), intent, state, entity, treasury_pending)

        # VERIFIED v2: authoritative_side_effects
        if intent.source_kind in ("TOWN_SERVICE", "TAX", "REPAIR_FEE", "SERVICE_FEE", "INFORMATION_PURCHASE"):
             return _service_result(state, intent, target_inventory)
        
        elif intent.source_kind in ("CARRIED_FOOD", "CORPSE_FOOD", "CARRIED_KIT"):
             return _used_up_result(state, intent, target_inventory, reservations, corpses_pending)

        elif intent.source_kind in ("RECRUIT", "CHEST"):
             # P0.1 Refinement: Source-level locks for world sources
             if reservations and reservations.get((intent.source_kind, intent.source_id), 0) > 0:
                 return TransactionResult(accepted=False, reason=ReasonCode.TARGET_LOCKED)

             if target_inventory.gold < intent.gold_cost:
                 return TransactionResult(accepted=False, reason=ReasonCode.ACTION_EXHAUSTION)
                 
             return TransactionResult(
                 accepted=True,
                 inventory_update=InventoryUpdate(
                      items_add=intent.items_add,
                      gold_delta=intent.gold_delta - intent.gold_cost
                 ),
                 identity_update=intent.identity_upd,
                 biological_update=intent.biological_upd,
                 attributes_update=intent.attributes_upd,
                 combat_update=intent.combat_upd,
                 strategic_update=intent.strategic_upd,
                 equipment_update=intent.equipment_upd,
                 reward_update=intent.reward_upd
             )
        
        elif intent.source_kind == "HOME_STORAGE":
             # Transfer between Entity and their private storage
             storage_id = entity.id
             storage = _storage_now(state, storage_id, home_storage_pending)
             
             # Validation: If Entity is Gaining (Withdraw), Storage must have items
             for item in intent.items_add:
                  have = sum(s.quantity for s in storage.items if s.item_id == item.item_id)
                  if have < item.quantity:
                       return TransactionResult(accepted=False, reason=ReasonCode.ACTION_EXHAUSTION)
             
             # Validation: If Entity is Giving (Deposit), Storage must have capacity
             if intent.items_remove:
                  if not InventoryService.can_add_items(storage, intent.items_remove):
                       return TransactionResult(accepted=False, reason=ReasonCode.INSUFFICIENT_CAPACITY)
             
             # Validation: If Entity is Giving (Deposit), Entity must have items
             for item in intent.items_remove:
                  have = sum(s.quantity for s in target_inventory.items if s.item_id == item.item_id)
                  if have < item.quantity:
                       return TransactionResult(accepted=False, reason=ReasonCode.ACTION_EXHAUSTION)

             return TransactionResult(
                 accepted=True,
                 inventory_update=InventoryUpdate(
                      items_add=intent.items_add,
                      items_remove=intent.items_remove
                 ),
                 home_storage_update=InventoryUpdate(
                      items_add=intent.items_remove,
                      items_remove=intent.items_add
                 )
             )
             
        return TransactionResult(accepted=False, reason=ReasonCode.UNKNOWN_SOURCE_KIND)
