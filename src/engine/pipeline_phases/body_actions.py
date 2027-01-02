"""The one place where a body's action stops, ends and starts (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), run after this tick's walks and blows.

Bodies in the order their actions started (a start of this tick counting as this tick), then by id, so of two that end on one thing the earlier starter gets it. For each: stop, end,
start. A body whose action ended, or was stopped by anything but its own choice, starts nothing in the same tick. A sort of action is an entry of ``_SORTS``: what stands at its
target, what refuses its start, and what it gives at its end. The record itself is written by the apply step only; this stages ``ActionUpdate``."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from math import floor
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Mapping, Optional, Tuple

from src.content.action_schema import OWN_CHOICE, TARGET_LEAVES
from src.content.actions import (
    action_row,
    action_ticks,
    harvest_action_for,
    request_of,
    wear_row_of,
)
from src.core.act_table import ACT_TABLE
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionRequest,
    ActionTarget,
    ActionUpdate,
    TargetSort,
)
from src.core.arrival import has_arrived
from src.core.busy import (
    ACTION_REQUESTS,
    EAT_ROW,
    ENDED_ACTION_KEY,
    STOP_ACTION_KEY,
    last_working_tick,
)
from src.core.enums import ReasonCode
from src.core.inventory import InventoryService, remove_stacks
from src.core.service_refusals import ServiceRefusal
from src.core.state import EquipSlot, ItemStack
from src.core.updates import (
    ChestUpdate,
    EntityUpdate,
    EquipmentUpdate,
    NavigationUpdate,
    ResourceTransferIntent,
    StaminaUpdate,
    TaskUpdate,
)
from src.engine.appraisal import can_gather_item
from src.engine.carcass import corpse_offer
from src.engine.domain.core_actions import interact_target_unavailable
from src.engine.interaction import (
    CANNOT_GATHER_REJECTION_KEY,
    note_unknown_corpse_item,
    note_unknown_item,
)
from src.engine.killed_this_tick import killed_this_tick
from src.engine.meals import carries_food, meal_offer
from src.engine.mending import (
    MEND_ACTION,
    carried_kit,
    mend_offer,
    mend_ticks,
    mend_transfer,
    smith_serves,
)
from src.engine.pipeline_phases.actor_validity import acts_refused
from src.engine.sleep_debt import SLEEP_ACTIONS, must_collapse
from src.engine.tactical_rest import may_not_begin
from src.engine.wear import wear_choice, wearable_now
from src.engine.work_shift import (
    SHIFT_ACTION,
    shift_offered,
    shift_startable,
    shift_ticks,
    shift_wage,
)

if TYPE_CHECKING:
    from src.content.action_schema import ActionRowDefinition
    from src.core.state import AuthoritativeState, EntityState
    from src.core.updates import StateUpdate

#: The row a thing that is no resource node is taken on.
_ROW_OF = {TargetSort.GROUND_ITEM: "pick_up", TargetSort.CORPSE: "loot", TargetSort.CHEST: "loot"}

#: Key in ``rejections_delta`` counting work broken off by a hit, a move or another choice.
INTERACTION_RESET_KEY = "INTERACTION_RESET"


def pending_task(entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Tuple[Optional[str], Mapping]:
    """The task in force after this tick's update."""
    task = ent_upd.task if ent_upd is not None else None
    work_kind, payload = entity.task.work_kind, entity.task.payload
    if task is not None:
        work_kind = task.work_kind_set if task.work_kind_set is not None else work_kind
        payload = task.payload_set if task.payload_set is not None else payload
    return work_kind, payload


def requested_action(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Optional[ActionRequest]:
    """The act the body's task asks for (a row of ``ACT_TABLE``), or None. A request the router refused asks for nothing. A repair that names no target is one with a kit."""
    work_kind, payload = pending_task(entity, ent_upd)
    act = ACT_TABLE.get(payload.get("action", ""))
    if work_kind != "ENTITY_ACT" or act is None or payload.get("outcome") == "FAILURE":
        return None
    sort = _SORTS[act.sort]
    what = sort.what(entity, payload.get("what", ""))
    for key, sorts in act.keys:
        if (number := payload.get(key)) is not None:
            target = _target_of(state, sorts, number, sort.answers_gone)
            return None if target is None else ActionRequest(act.sort, sort.aim(entity, target), what)
    return None if act.keyless is None else ActionRequest(act.sort, ActionTarget(act.keyless, entity.id), what)


def _target_of(state: AuthoritativeState, sorts: Tuple[TargetSort, ...], number: Any, answers_gone: bool) -> Optional[ActionTarget]:
    """The target ``number`` names among ``sorts``, in order, or None. With ``answers_gone`` a target that is gone is still named, so its start says so and the request
    does not stand for ever."""
    if not isinstance(number, int):
        return None
    things: Dict[TargetSort, Mapping] = {  # where the number of a target of each sort the act table looks up is found
        TargetSort.NODE: state.resource_nodes, TargetSort.GROUND_ITEM: state.ground_items, TargetSort.CORPSE: state.corpses,
        TargetSort.CHEST: state.chests, TargetSort.BUILDING: state.buildings,
    }
    found = next((ActionTarget(sort, number) for sort in sorts if number in things[sort]), None)
    return ActionTarget(sorts[0], number) if found is None and answers_gone else found


@dataclass(frozen=True, slots=True)
class _Thing:
    """What stands at the target of an action now."""

    position: tuple
    reason: Optional[ReasonCode]  # why it is not open; None: it is there and serves this body
    fits: bool = True  # and the body can carry it
    source_kind: str = ""
    items: Tuple[ItemStack, ...] = ()
    building: Optional[Any] = None
    reach: Optional[float] = None  # how close the body must be (Manhattan tiles); None: arrived at ``position``
    transfer: Optional[ResourceTransferIntent] = None  # what the end gives, for a sort whose offer is one whole transfer
    note: Optional[EntityUpdate] = None  # written on the body when ``reason`` refuses its start or stops its act

    def within(self, position: tuple) -> bool:
        """True when a body at ``position`` can act on it."""
        if self.reach is None:
            return bool(has_arrived(position, self.position))
        return bool(abs(position[0] - self.position[0]) + abs(position[1] - self.position[1]) <= self.reach)

    @property
    def open(self) -> bool:
        """It gives this body something."""
        return self.reason is None


@dataclass(frozen=True, slots=True)
class _Taken:
    """What earlier bodies took from one thing this tick: the goods by item id, and whether its coin went."""

    goods: Counter[str]
    coin: bool = False

    def joined(self, other: Optional["_Taken"]) -> "_Taken":
        return self if other is None else _Taken(self.goods + other.goods, self.coin or other.coin)


@dataclass
class _Turn:
    """What one body's action comes to in this tick."""

    entity: EntityState
    answered: bool  # its task's request is taken up: the task is emptied
    may_start: bool = True
    change: ActionUpdate = ActionUpdate()
    chest: Optional[ChestUpdate] = None
    taken: Optional[Tuple[ActionTarget, _Taken]] = None  # what this body took from a thing: a later body finds that much less
    ended: Optional[str] = None  # the wake event the body is left with in its task: its action ended, or its target went
    out: EntityUpdate = field(init=False)  # everything else the turn writes on the body

    def __post_init__(self) -> None:
        self.out = EntityUpdate(entity_id=self.entity.id)

    def transfer(self, intent: ResourceTransferIntent) -> None:
        """One more transfer of this body."""
        self.out = self.out.merge(EntityUpdate(entity_id=self.entity.id, resource_transfers=[intent]))

    def put_on(self, slot: EquipSlot, item_id: str) -> None:
        """``item_id`` goes into ``slot``."""
        self.out = self.out.merge(EntityUpdate(entity_id=self.entity.id, equipment=EquipmentUpdate(wear={slot: item_id})))

    def pay(self, price: float) -> None:
        """``price`` of stamina, when the row has one."""
        if price:
            self.out = self.out.merge(EntityUpdate(entity_id=self.entity.id, stamina_update=StaminaUpdate(current_delta=-price)))

    def applied_to(self, ent_upd: Optional[EntityUpdate], e_id: int) -> Optional[EntityUpdate]:
        """``ent_upd`` with this turn staged on it, or None when the turn changes nothing."""
        if self.change.is_noop() and not self.answered and self.out.is_noop():
            return None
        staged = ent_upd or EntityUpdate(entity_id=e_id)
        if not self.change.is_noop():
            staged = replace(staged, action=staged.action.merge(self.change) if staged.action else self.change)
        if self.answered or self.ended:  # the record, not the task, says the body is at work
            payload = {} if self.ended is None else {ENDED_ACTION_KEY: self.ended}
            staged = replace(staged, task=replace(staged.task or TaskUpdate(), work_kind_set="ENTITY_ACT", payload_set=payload))
        return staged.merge(self.out)


# -------------------------------------------------------------------------------------------------- the ``take`` sort: nodes, ground items, corpses, chests
_Offer = Optional[Tuple[tuple, Optional[List[ItemStack]]]]  # (position, what this body would get; None: nothing for it), or None: gone


def _node_offer(state: AuthoritativeState, update: StateUpdate, entity: EntityState, number: int, taken: Optional[_Taken]) -> _Offer:
    node = state.resource_nodes.get(number)
    if node is None:
        return None
    charges = node.remaining_charges - (0 if taken is None else sum(taken.goods.values()))
    open_to_it = charges > 0 and can_gather_item(entity, node.yields_item)
    return node.position, [ItemStack(node.yields_item, 1)] if open_to_it else None


def _item_offer(state: AuthoritativeState, update: StateUpdate, entity: EntityState, number: int, taken: Optional[_Taken]) -> _Offer:
    item = state.ground_items.get(number)
    return None if item is None else (item.position, None if taken is not None else item.stack())


def _corpse_offered(state: AuthoritativeState, update: StateUpdate, entity: EntityState, number: int, taken: Optional[_Taken]) -> _Offer:
    corpse = state.corpses.get(number)
    if corpse is None:
        return None
    if taken is None:
        return corpse.position, corpse_offer(entity, state, corpse)
    # Of the takers of one tick the coin goes to the lowest id (the resolver works in id order and moves all of it at once); what is left of the goods is offered.
    left = replace(corpse, items=remove_stacks(list(corpse.items), _stacks(taken)), gold=0 if taken.coin else corpse.gold)
    return corpse.position, corpse_offer(entity, state, left) or None


def _stacks(taken: Optional[_Taken]) -> List[ItemStack]:
    """The goods of ``taken`` as stacks."""
    return [] if taken is None else [ItemStack(item_id, quantity) for item_id, quantity in taken.goods.items()]


def _chest_offer(state: AuthoritativeState, update: StateUpdate, entity: EntityState, number: int, taken: Optional[_Taken]) -> _Offer:
    chest = state.chests.get(number)
    if chest is None:
        return None
    shut = chest.cooldown_remaining > 0 or number in update.chest_updates  # one body empties it in a tick
    return chest.position, None if shut else list(chest.items)


_OFFERS = {TargetSort.NODE: _node_offer, TargetSort.GROUND_ITEM: _item_offer, TargetSort.CORPSE: _corpse_offered, TargetSort.CHEST: _chest_offer}


def _find_take(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest,
               taken: Mapping[ActionTarget, _Taken]) -> Optional[_Thing]:
    """The thing asked for and what ``entity`` would get from it, or None when it is gone. ``taken`` holds what earlier bodies took this tick."""
    target = request.target
    offer = _OFFERS[target.sort](state, update, entity, target.number, taken.get(target))
    if offer is None:
        return None
    position, items = offer
    if items is None:
        reason = interact_target_unavailable(state, entity, target.number) if target.sort is TargetSort.NODE else None  # None: others of this tick took the rest
        return _Thing(position, reason or ReasonCode.SOURCE_DEPLETED, source_kind=target.sort.value)
    return _Thing(position, None, InventoryService.can_add_items(entity.inventory, items), target.sort.value, tuple(items))


def _refuse_take(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` with what the content or the body may not do counted, when the thing offers this body nothing it can carry; None when it may be taken."""
    target = request.target
    if not thing.open:
        node = state.resource_nodes.get(target.number)
        if node is not None and node.remaining_charges > 0 and not can_gather_item(entity, node.yields_item):  # it yields, but not to this body
            return _counted(update, CANNOT_GATHER_REJECTION_KEY)
        return _name_unknown(state, update, entity, target)
    if thing.fits:
        return None
    if InventoryService.unknown_item_ids(list(thing.items)):
        return note_unknown_item(update, state.tick, entity.id, target.number)
    return update


def _plan_take(state: AuthoritativeState, entity: EntityState, request: ActionRequest) -> Tuple[str, int]:
    """The row the taking runs on, and how many ticks this body needs."""
    target = request.target
    if target.sort is TargetSort.NODE:
        node = state.resource_nodes[target.number]
        action_id = harvest_action_for(node.kind)
        return action_id, action_ticks(action_id, entity.attributes, node.required_ticks)
    action_id = _ROW_OF[target.sort]
    return action_id, action_ticks(action_id, entity.attributes)


def _end_take(state: AuthoritativeState, turn: _Turn, thing: _Thing, record: ActionRecord, share: Optional[float]) -> None:
    """What the thing offers (``share`` of each stack, cut down to whole ones, when stopped early), through the transfer resolver, and a chest shut until it fills again."""
    items = list(thing.items) if share is None else [replace(s, quantity=n) for s in thing.items if (n := floor(round(s.quantity * share, 6))) > 0]
    if share is not None and not items:
        return
    target = record.target
    turn.transfer(ResourceTransferIntent(source_id=target.number, source_kind=thing.source_kind, items_add=items, transfer_kind="AUTO"))
    goods: Counter[str] = Counter()
    for stack in items:
        goods[stack.item_id] += stack.quantity
    coin = target.sort is TargetSort.CORPSE and target.number in state.corpses and state.corpses[target.number].gold > 0  # the resolver moves all of a body's coin with a loot
    turn.taken = target, _Taken(goods, coin)
    if target.sort is TargetSort.CHEST:
        chest = state.chests[target.number]
        turn.chest = ChestUpdate(chest_id=chest.id, items_set=[], cooldown_set=chest.respawn_tick or 100)


# -------------------------------------------------------------------------------------------------- the ``work`` sort: a paid shift at a building
def _find_work(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest,
               taken: Mapping[ActionTarget, _Taken]) -> Optional[_Thing]:
    """The building worked at, open while it still offers work and serves this body; None when it is gone."""
    building = state.buildings.get(request.target.number)
    if building is None:
        return None
    return _Thing(building.position, None if shift_offered(state, entity, building) else ReasonCode.PLACE_CLOSED, building=building)


def _refuse_work(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` when no shift may start here now, None when it may: the one predicate (`work_shift.shift_startable`), asked again."""
    return None if shift_startable(state, entity, thing.building) else update


def _plan_work(state: AuthoritativeState, entity: EntityState, request: ActionRequest) -> Tuple[str, int]:
    """The row of a shift and its length for this body."""
    return SHIFT_ACTION, shift_ticks(entity)


def _end_work(state: AuthoritativeState, turn: _Turn, thing: _Thing, record: ActionRecord, share: Optional[float]) -> None:
    """The wage: whole, or ``share`` of it."""
    wage = shift_wage(state, turn.entity, thing.building, record.since_tick, share)
    if wage is not None:
        turn.transfer(wage)


# -------------------------------------------------------------------------------------------------- the ``mend`` sort: worn gear, at a smith or with a carried kit
def _find_mend(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest,
               taken: Mapping[ActionTarget, _Taken]) -> Optional[_Thing]:
    """The body's own kit, open while it is carried, or the smith, open while it serves this body; None when the building is gone."""
    if request.target.sort is TargetSort.SELF:
        return _Thing(entity.navigation.position, None if carried_kit(entity) is not None else ReasonCode.SOURCE_MISSING)
    building = state.buildings.get(request.target.number)
    if building is None:
        return None
    return _Thing(building.position, None if smith_serves(entity, building) else ReasonCode.PLACE_CLOSED, building=building)


def _refuse_mend(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` when there is no smith or kit, or nothing to mend or to pay it with (counted), None when the repair may start."""
    if not thing.open:
        return update
    reason = mend_offer(entity, request.target.sort is TargetSort.SELF)[1]
    return None if reason is None else _counted(update, reason)


def _plan_mend(state: AuthoritativeState, entity: EntityState, request: ActionRequest) -> Tuple[str, int]:
    """The row of a repair and its length for this body."""
    return MEND_ACTION, mend_ticks(entity)


def _end_mend(state: AuthoritativeState, turn: _Turn, thing: _Thing, record: ActionRecord, share: Optional[float]) -> Optional[str]:
    """What is worn now is mended and paid, in one transfer; else the key that says why not."""
    with_kit = record.target.sort is TargetSort.SELF
    mend, reason = mend_offer(turn.entity, with_kit)
    if mend is None:
        return reason
    turn.transfer(mend_transfer(turn.entity, record.target, record.since_tick, mend, carried_kit(turn.entity) if with_kit else None))
    return None


# -------------------------------------------------------------------------------------------------- the ``wear`` sort: a carried weapon or armour put on
def _find_wear(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest,
               taken: Mapping[ActionTarget, _Taken]) -> Optional[_Thing]:
    """The item named, open while it is carried and still worth wearing."""
    reason = None
    if wearable_now(entity, request.what) is None:
        carried = any(stack.item_id == request.what and stack.quantity > 0 for stack in entity.inventory.items)
        reason = ReasonCode.ITEM_NOT_WORTH_WEARING if carried else ReasonCode.SOURCE_MISSING
    return _Thing(entity.navigation.position, reason)


def _refuse_wear(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` when the item may not be put on, None when it may."""
    return None if thing.open else update


def _plan_wear(state: AuthoritativeState, entity: EntityState, request: ActionRequest) -> Tuple[str, int]:
    """The row the item is put on by and its length for this body."""
    action_id = wear_row_of(request.what)
    return action_id, action_ticks(action_id, entity.attributes)


def _end_wear(state: AuthoritativeState, turn: _Turn, thing: _Thing, record: ActionRecord, share: Optional[float]) -> None:
    """The item goes on. The apply step leaves the slot as it is when the item has left the bag in the same tick."""
    slot = wearable_now(turn.entity, record.what)
    if slot is not None:
        turn.put_on(slot, record.what)


def _named(entity: EntityState, named: str) -> str:
    """What the request is about: as the payload names it."""
    return named


def _as_asked(entity: EntityState, target: ActionTarget) -> ActionTarget:
    """The target as the payload names it."""
    return target


def _meal_source(entity: EntityState, target: ActionTarget) -> ActionTarget:
    """A meal asked of an inn by a body with food in its bag is eaten from the bag: it pays only with nothing to eat."""
    if target.sort is TargetSort.BUILDING and carries_food(entity):
        return ActionTarget(TargetSort.SELF, entity.id)
    return target


def _wear_named(entity: EntityState, named: str) -> str:
    """The item named, else (a saved request from before the item was named) the one worth wearing now."""
    return named or (wear_choice(entity) or (None, ""))[1]


# -------------------------------------------------------------------------------------------------- the ``consume`` sort: a meal from the bag, at a carcass or at an inn
def _find_consume(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest,
                  taken: Mapping[ActionTarget, _Taken]) -> Optional[_Thing]:
    """The meal asked for, as `meals.meal_offer` answers it. Never None: a target that is gone is a meal with no source, so the body is told why."""
    offer = meal_offer(state, entity, request.target, request.what, _stacks(taken.get(request.target)))
    position = entity.navigation.position if offer is None else offer.position
    reason = ReasonCode.SOURCE_MISSING if offer is None else offer.reason
    note = None
    if reason is not None:
        refusal = None
        if offer is not None and offer.serves and reason is ReasonCode.INSUFFICIENT_GOLD:  # a refused payment is also a counted record about the way
            refusal = ServiceRefusal("EAT", request.target.number, int(state.tick), reason.value)
        note = EntityUpdate(entity_id=entity.id, navigation=NavigationUpdate(failure_reason=reason, service_refusal_add=refusal))
    return _Thing(position, reason, reach=None if offer is None else offer.reach, transfer=None if offer is None else offer.transfer,
                  items=() if offer is None else offer.used, note=note)


def _refuse_consume(state: AuthoritativeState, update: StateUpdate, entity: EntityState, request: ActionRequest, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` when there is no meal, None when it may begin."""
    return None if thing.open else update


def _plan_consume(state: AuthoritativeState, entity: EntityState, request: ActionRequest) -> Tuple[str, int]:
    """The row of a meal and its length for this body."""
    return EAT_ROW, action_ticks(EAT_ROW, entity.attributes)


def _end_consume(state: AuthoritativeState, turn: _Turn, thing: _Thing, record: ActionRecord, share: Optional[float]) -> None:
    """The meal, in one transfer. A delivered inn meal ends the body's held refusals of that inn."""
    target = record.target
    if thing.transfer is None:  # an open meal always has one
        return
    turn.transfer(replace(thing.transfer, transaction_id=f"eat:{turn.entity.id}:{target.number}:{record.since_tick}"))
    if target.sort is TargetSort.CORPSE:
        turn.taken = target, _Taken(Counter({stack.item_id: stack.quantity for stack in thing.items}))
    elif target.sort is TargetSort.BUILDING and any(r.action == "EAT" and r.building == target.number for r in turn.entity.navigation.service_refusals):
        turn.out = turn.out.merge(EntityUpdate(entity_id=turn.entity.id, navigation=NavigationUpdate(service_refusal_clear=("EAT", target.number))))


@dataclass(frozen=True, slots=True)
class _Sort:
    """What one sort of action does at its target. ``find``, ``refuse`` and ``plan`` get the whole request; ``end`` may return the key that counts why it gave nothing."""

    find: Callable[..., Optional[_Thing]]
    refuse: Callable[..., Optional["StateUpdate"]]
    plan: Callable[..., Tuple[str, int]]
    end: Callable[..., Optional[str]]
    taken_up_out_of_reach: bool  # a request from too far is taken up, not left to stand
    what: Callable[..., str] = _named  # what the request is about, from the body and what its payload names
    answers_gone: bool = False  # a target that is gone still makes a request, which ``find`` answers
    aim: Callable[..., ActionTarget] = _as_asked  # where the act is really done, from the body and the target its payload names


_SORTS: Dict[str, _Sort] = {
    "take": _Sort(_find_take, _refuse_take, _plan_take, _end_take, False),
    "work": _Sort(_find_work, _refuse_work, _plan_work, _end_work, True),
    "mend": _Sort(_find_mend, _refuse_mend, _plan_mend, _end_mend, True),
    "wear": _Sort(_find_wear, _refuse_wear, _plan_wear, _end_wear, True, what=_wear_named),
    "consume": _Sort(_find_consume, _refuse_consume, _plan_consume, _end_consume, True, answers_gone=True, aim=_meal_source),
}


def _counted(update: StateUpdate, key: str) -> StateUpdate:
    """``update`` with one more rejection under ``key``."""
    counts = update.rejections_delta
    return replace(update, rejections_delta={**counts, key: counts.get(key, 0) + 1})


def _noted(update: StateUpdate, reason: Optional[str]) -> StateUpdate:
    """``update`` with the reason a sort's end returned counted, when it returned one."""
    return update if reason is None else _counted(update, reason)


# -------------------------------------------------------------------------------------------------- the common order: stop, end, start
def actions_trigger_phase(state: AuthoritativeState, update: StateUpdate) -> bool:
    """A running action, or a request for one, must be seen on a tick that marks nobody dirty."""
    if any(e.action is not None or e.task.payload.get("action") in ACTION_REQUESTS or STOP_ACTION_KEY in e.task.payload for e in state.entities.values()):
        return True
    return any(u.task is not None and (u.task.payload_set or {}).get("action") in ACTION_REQUESTS for u in update.entity_updates.values())


def _position(entity: EntityState, ent_upd: Optional[EntityUpdate]) -> tuple:
    return ent_upd.new_position if ent_upd is not None and ent_upd.new_position is not None else entity.navigation.position


def _hit_hard(entity: EntityState, ent_upd: Optional[EntityUpdate], row: ActionRowDefinition) -> bool:
    """This tick's damage reaches the row's share of health (above it) or its points (at or above them)."""
    damage = ent_upd.combat.damage_taken if ent_upd is not None and ent_upd.combat else 0
    if damage <= 0:
        return False
    if row.hit_points is not None and damage >= row.hit_points:
        return True
    return row.hit_share is not None and damage > entity.combat.max_hp * row.hit_share


def _chose_other(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], record: ActionRecord) -> Optional[ActionClearReason]:
    """Why the body's task says it does something else now. A running action leaves the task empty, so any task written for it is a request."""
    task = ent_upd.task if ent_upd is not None else None
    written = task is not None and (task.work_kind_set is not None or task.payload_set is not None)
    payload = pending_task(entity, ent_upd)[1]
    if not (written or payload):
        return None
    if requested_action(state, entity, ent_upd) == request_of(record):
        return None
    if payload.get("action") in SLEEP_ACTIONS and must_collapse(entity.biological.sleep_debt):
        return ActionClearReason.COLLAPSED
    return ActionClearReason.CHOSE_OTHER


def _body_gave_out(entity: EntityState, ent_upd: Optional[EntityUpdate], *, refusal: bool = True) -> Optional[ActionClearReason]:
    """Death and collapse end every action; ``refusal`` also counts a stun, a freeze or sleep, which end every action but a swing."""
    if killed_this_tick(entity, ent_upd) or not entity.combat.alive or not entity.lifecycle.active:
        return ActionClearReason.DIED
    if (refusal and acts_refused(entity)) or must_collapse(entity.biological.sleep_debt):
        return ActionClearReason.COLLAPSED
    return None


def _swing_turn(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], record: ActionRecord,
                row: ActionRowDefinition) -> _Turn:
    """A strike's record keeps the time only: the blow part lands the hit. Its row says what ends it early (``stopped_by``)."""
    reason = _body_gave_out(entity, ent_upd, refusal=False)
    if reason is None and OWN_CHOICE in row.stopped_by:
        reason = _chose_other(state, entity, ent_upd, record)
    if reason is None and TARGET_LEAVES in row.stopped_by and record.target.number not in state.entities:
        reason = ActionClearReason.TARGET_GONE
    if reason is None and state.tick >= record.until_tick:
        reason = ActionClearReason.FINISHED
    change = ActionUpdate() if reason is None else ActionUpdate(clear=True, clear_reason=reason)
    return _Turn(entity, answered=STOP_ACTION_KEY in pending_task(entity, ent_upd)[1], may_start=False, change=change)


def _stop_reason(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], record: ActionRecord,
                 thing: Optional[_Thing]) -> Optional[ActionClearReason]:
    """Why the running action stops this tick, or None."""
    row = action_row(record.action)
    gave_out = _body_gave_out(entity, ent_upd)
    if gave_out is not None:
        return gave_out
    chosen = _chose_other(state, entity, ent_upd, record)
    if chosen is not None:
        return chosen
    if _hit_hard(entity, ent_upd, row):
        return ActionClearReason.HIT
    if row.stamina_per_tick > 0 and entity.stamina.current < row.stamina_per_tick:
        return ActionClearReason.NO_STAMINA
    if thing is None or not thing.open:
        return ActionClearReason.TARGET_GONE
    moved = ent_upd is not None and ent_upd.moved_this_tick
    if moved or not thing.within(_position(entity, ent_upd)):
        return ActionClearReason.OUT_OF_REACH
    if not thing.fits:
        return ActionClearReason.BAG_FULL
    return None


#: The mark left by a stop the plan asked for: the body decides on the next tick, as after an action that ended.
_ASKED_TO_STOP = "action_ended"

#: The stop reasons counted as a broken-off interaction.
_BROKEN_OFF = (ActionClearReason.HIT, ActionClearReason.OUT_OF_REACH, ActionClearReason.CHOSE_OTHER)


def _name_unknown(state: AuthoritativeState, update: StateUpdate, entity: EntityState, target: ActionTarget) -> StateUpdate:
    """An item id no content knows is left out of a corpse's offer, so it is named when the body is done with the corpse."""
    if target.sort is not TargetSort.CORPSE or target.number not in state.corpses:
        return update
    return note_unknown_corpse_item(update, state, entity, state.corpses[target.number])


def _may_work(entity: EntityState, ent_upd: Optional[EntityUpdate], tick: int) -> bool:
    """Whether this body may start anything this tick: the time of its last step is over too (the walking clock)."""
    return (entity.combat.alive and entity.lifecycle.active and not killed_this_tick(entity, ent_upd) and not acts_refused(entity)
            and not must_collapse(entity.biological.sleep_debt) and not (ent_upd is not None and ent_upd.moved_this_tick)
            and tick >= entity.navigation.step_ready_tick)


def _start(state: AuthoritativeState, update: StateUpdate, ent_upd: Optional[EntityUpdate], turn: _Turn,
           taken: Mapping[ActionTarget, _Taken]) -> StateUpdate:
    """Starts what the task asks for when the body may, and puts the new record on ``turn``. A request that cannot start is taken up, so the body decides anew."""
    entity = turn.entity
    request = requested_action(state, entity, ent_upd)
    if request is None or not _may_work(entity, ent_upd, state.tick):
        return update
    sort = _SORTS[request.sort]
    thing = sort.find(state, update, entity, request, taken)
    if thing is None or not thing.within(_position(entity, ent_upd)):
        turn.answered = turn.answered or sort.taken_up_out_of_reach
        return update
    refused = sort.refuse(state, update, entity, request, thing)
    if refused is not None:
        turn.answered = True
        return refused if thing.note is None else _told(refused, turn, thing)  # only a sort that writes a note says why here
    action_id, length = sort.plan(state, entity, request)
    row = action_row(action_id)
    if (barred := may_not_begin(state, entity, row)) is not None:
        turn.answered = True
        return _counted(update, barred)
    if entity.stamina.current < row.stamina_per_tick * length:
        turn.answered = True  # it cannot pay for the whole: the request is taken up and the body decides anew
        return update
    record = ActionRecord(action=action_id, target=request.target, since_tick=state.tick, until_tick=last_working_tick(state.tick, length), what=request.what)
    turn.answered = True
    turn.pay(row.stamina_per_tick)
    if record.until_tick <= state.tick:  # an action of one tick ends in the tick it starts
        update = _noted(update, sort.end(state, turn, thing, record, None))
        turn.ended = "action_ended"
    else:
        turn.change = turn.change.merge(ActionUpdate(set_record=record))
    return update


def _told(update: StateUpdate, turn: _Turn, thing: _Thing) -> StateUpdate:
    """``update`` with why the thing gives nothing counted, and the thing's note written on the body; unchanged when it is open."""
    if thing.note is not None:
        turn.out = turn.out.merge(thing.note)
    return update if thing.reason is None else _counted(update, f"ACTION_{thing.reason.name}")


def _part_done(state: AuthoritativeState, record: ActionRecord, row: ActionRowDefinition) -> float:
    """The share of the whole a stopped action is worth: the ticks done (not the tick of the stop) of its length, by the row's ``part_worth``."""
    length = record.until_tick - record.since_tick + 1
    return (state.tick - record.since_tick) / length * (1.0 if row.part_worth is None else row.part_worth)


def _stop_or_end(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate],
                 taken: Mapping[ActionTarget, _Taken]) -> Tuple[StateUpdate, _Turn]:
    """The first two steps: the running action stops, ends or goes on. A body with none may start."""
    asked = STOP_ACTION_KEY in pending_task(entity, ent_upd)[1]
    record = entity.action
    if record is None:
        return update, _Turn(entity, answered=asked, may_start=not asked, ended=_ASKED_TO_STOP if asked else None)
    row = action_row(record.action)
    if row.sort == "strike":
        return update, _swing_turn(state, entity, ent_upd, record, row)
    sort = _SORTS[row.sort]
    thing = sort.find(state, update, entity, request_of(record), taken)
    reason = _stop_reason(state, entity, ent_upd, record, thing)
    if reason is not None:
        turn = _Turn(entity, answered=asked, may_start=reason is ActionClearReason.CHOSE_OTHER and not asked,
                     change=ActionUpdate(clear=True, clear_reason=reason),
                     ended="target_gone" if reason is ActionClearReason.TARGET_GONE else _ASKED_TO_STOP if asked else None)
        if reason is ActionClearReason.TARGET_GONE:
            update = _name_unknown(state, update, entity, record.target)
            if thing is not None:  # it is there and says why it gives nothing
                update = _told(update, turn, thing)
        if row.when_stopped == "part" and reason is not ActionClearReason.DIED and thing is not None:  # a thing that is gone pays nothing
            update = _noted(update, sort.end(state, turn, thing, record, _part_done(state, record, row)))
        return update, turn
    turn = _Turn(entity, answered=requested_action(state, entity, ent_upd) == request_of(record), may_start=False)
    turn.pay(row.stamina_per_tick)
    if state.tick >= record.until_tick and thing is not None:
        turn.change = ActionUpdate(clear=True, clear_reason=ActionClearReason.FINISHED)
        update = _noted(update, sort.end(state, turn, thing, record, None))
        turn.ended = "action_ended"
        update = _name_unknown(state, update, entity, record.target)
    return update, turn


def _take_turn(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate],
               taken: Mapping[ActionTarget, _Taken]) -> Optional[Tuple[StateUpdate, _Turn]]:
    """One body's stop, end and start, or None when it has no action and asks for none."""
    payload = pending_task(entity, ent_upd)[1]
    if not (entity.action is not None or STOP_ACTION_KEY in payload or payload.get("action") in ACTION_REQUESTS):
        return None
    update, turn = _stop_or_end(state, update, entity, ent_upd, taken)
    if turn.may_start:
        update = _start(state, update, ent_upd, turn, taken)
    if turn.chest is not None:
        update = replace(update, chest_updates={**update.chest_updates, turn.chest.chest_id: turn.chest})
    return update, turn


class BodyActionPhase:
    """Stops, ends and starts the actions of all bodies, the earlier started first, then by id."""

    @staticmethod
    def run(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """``update`` with each body's record change, the paid stamina, what an ended or stopped action gives and the emptied task of a taken request."""
        refined = dict(update.entity_updates)
        taken: Dict[ActionTarget, _Taken] = {}
        resets = 0
        order = sorted((state.tick if e.action is None else e.action.since_tick, e_id) for e_id, e in state.entities.items())
        for _, e_id in order:
            ent_upd = refined.get(e_id)
            done = _take_turn(state, update, state.entities[e_id], ent_upd, taken)
            if done is None:
                continue
            update, turn = done
            if turn.taken is not None:
                target, goods = turn.taken
                taken[target] = goods.joined(taken.get(target))
            if turn.change.clear_reason in _BROKEN_OFF:
                resets += 1
            staged = turn.applied_to(ent_upd, e_id)
            if staged is not None:
                refined[e_id] = staged

        counts = update.rejections_delta
        if resets:
            counts = {**counts, INTERACTION_RESET_KEY: counts.get(INTERACTION_RESET_KEY, 0) + resets}
        return replace(update, entity_updates=refined, rejections_delta=counts)
