"""The one place where a body's action stops, ends and starts (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), run after this tick's walks and blows.

Bodies by id, and for each: stop, end, start. A body whose action ended, or was stopped by anything but its own choice, starts nothing in the same tick. Today it takes (the ``take`` sort)
from a resource node, a ground item, a corpse or a chest; a new sort is a new entry of ``_ENDINGS``. The record itself is written by the apply step only; this stages ``ActionUpdate``."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Callable, Dict, List, Mapping, Optional, Tuple

from src.content.actions import action_row, action_ticks, harvest_action_for
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    ActionUpdate,
    TargetSort,
)
from src.core.arrival import has_arrived
from src.core.busy import STOP_ACTION_KEY, gathering, last_working_tick
from src.core.inventory import InventoryService
from src.core.state import ItemStack
from src.core.updates import (
    ChestUpdate,
    EntityUpdate,
    ResourceTransferIntent,
    StaminaUpdate,
    TaskUpdate,
)
from src.engine.appraisal import can_gather_item
from src.engine.carcass import corpse_offer
from src.engine.interaction import (
    CANNOT_GATHER_REJECTION_KEY,
    note_unknown_corpse_item,
    note_unknown_item,
)
from src.engine.killed_this_tick import killed_this_tick
from src.engine.pipeline_phases.actor_validity import acts_refused
from src.engine.sleep_debt import SLEEP_ACTIONS, must_collapse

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


def requested_target(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Optional[ActionTarget]:
    """The thing the body's task asks to take from, or None. A request the router refused asks for nothing."""
    work_kind, payload = pending_task(entity, ent_upd)
    if work_kind != "ENTITY_ACT" or payload.get("action") != "INTERACT" or payload.get("outcome") == "FAILURE":
        return None
    number = payload.get("target_id")
    if not isinstance(number, int):
        return None
    for sort, things in ((TargetSort.NODE, state.resource_nodes), (TargetSort.GROUND_ITEM, state.ground_items),
                         (TargetSort.CORPSE, state.corpses), (TargetSort.CHEST, state.chests)):
        if number in things:
            return ActionTarget(sort, number)
    return None


@dataclass(frozen=True, slots=True)
class _Thing:
    """What stands at the target of an action now."""

    source_kind: str
    position: tuple
    items: Optional[List[ItemStack]]  # what this body would get; None: nothing for it


def _find(state: AuthoritativeState, update: StateUpdate, entity: EntityState, target: ActionTarget) -> Optional[_Thing]:
    """The thing at ``target`` and what ``entity`` would get from it, or None when it is gone."""
    number = target.number
    if target.sort is TargetSort.NODE:
        node = state.resource_nodes.get(number)
        if node is None:
            return None
        open_to_it = node.remaining_charges > 0 and can_gather_item(entity, node.yields_item)
        return _Thing("NODE", node.position, [ItemStack(node.yields_item, 1)] if open_to_it else None)
    if target.sort is TargetSort.GROUND_ITEM:
        item = state.ground_items.get(number)
        return None if item is None else _Thing("GROUND_ITEM", item.position, item.stack())
    if target.sort is TargetSort.CORPSE:
        corpse = state.corpses.get(number)
        return None if corpse is None else _Thing("CORPSE", corpse.position, corpse_offer(entity, state, corpse))
    chest = state.chests.get(number)
    if chest is None:
        return None
    shut = chest.cooldown_remaining > 0 or number in update.chest_updates  # one body empties it in a tick
    return _Thing("CHEST", chest.position, None if shut else list(chest.items))


def actions_trigger_phase(state: AuthoritativeState, update: StateUpdate) -> bool:
    """A running action, or a request for one, must be seen on a tick that marks nobody dirty."""
    if any(e.action is not None or e.task.payload.get("action") == "INTERACT" or STOP_ACTION_KEY in e.task.payload for e in state.entities.values()):
        return True
    return any(u.task is not None and (u.task.payload_set or {}).get("action") == "INTERACT" for u in update.entity_updates.values())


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
    work_kind, payload = pending_task(entity, ent_upd)
    if not (written or payload):
        return None
    if work_kind == "ENTITY_ACT" and payload.get("action") == "INTERACT" and requested_target(state, entity, ent_upd) == record.target:
        return None
    if payload.get("action") in SLEEP_ACTIONS and must_collapse(entity.biological.sleep_debt):
        return ActionClearReason.COLLAPSED
    return ActionClearReason.CHOSE_OTHER


def _stop_reason(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], record: ActionRecord,
                 thing: Optional[_Thing]) -> Optional[ActionClearReason]:
    """Why the running action stops this tick, or None."""
    row = action_row(record.action)
    if killed_this_tick(entity, ent_upd) or not entity.combat.alive or not entity.lifecycle.active:
        return ActionClearReason.DIED
    if acts_refused(entity) or must_collapse(entity.biological.sleep_debt):
        return ActionClearReason.COLLAPSED
    chosen = _chose_other(state, entity, ent_upd, record)
    if chosen is not None:
        return chosen
    if _hit_hard(entity, ent_upd, row):
        return ActionClearReason.HIT
    if row.stamina_per_tick > 0 and entity.stamina.current < row.stamina_per_tick:
        return ActionClearReason.NO_STAMINA
    if thing is None or thing.items is None:
        return ActionClearReason.TARGET_GONE
    moved = ent_upd is not None and ent_upd.moved_this_tick
    if moved or not has_arrived(_position(entity, ent_upd), thing.position):
        return ActionClearReason.OUT_OF_REACH
    if not InventoryService.can_add_items(entity.inventory, thing.items):
        return ActionClearReason.BAG_FULL
    return None


def _take(thing: _Thing, number: int) -> ResourceTransferIntent:
    """The ``take`` ending: what the thing offers, through the transfer resolver."""
    return ResourceTransferIntent(source_id=number, source_kind=thing.source_kind, items_add=list(thing.items or []), transfer_kind="AUTO")


#: The stop reasons counted as a broken-off interaction.
_BROKEN_OFF = (ActionClearReason.HIT, ActionClearReason.OUT_OF_REACH, ActionClearReason.CHOSE_OTHER)

#: How an action ends, by its row's sort.
_ENDINGS: Dict[str, Callable[[_Thing, int], ResourceTransferIntent]] = {"take": _take}


def _end(state: AuthoritativeState, turn: _Turn, thing: _Thing, row: ActionRowDefinition, target: ActionTarget) -> None:
    """Puts the ending of an action on ``turn``: its goods, and a chest shut until it fills again."""
    turn.transfer = _ENDINGS[row.sort](thing, target.number)
    if target.sort is TargetSort.CHEST:
        chest = state.chests[target.number]
        turn.chest = ChestUpdate(chest_id=chest.id, items_set=[], cooldown_set=chest.respawn_tick or 100)


def _name_unknown(state: AuthoritativeState, update: StateUpdate, entity: EntityState, target: ActionTarget) -> StateUpdate:
    """An item id no content knows is left out of a corpse's offer, so it is named when the body is done with the corpse."""
    if target.sort is not TargetSort.CORPSE or target.number not in state.corpses:
        return update
    return note_unknown_corpse_item(update, state, entity, state.corpses[target.number])


def _may_work(entity: EntityState, ent_upd: Optional[EntityUpdate]) -> bool:
    """Whether this body may start anything this tick."""
    return (entity.combat.alive and entity.lifecycle.active and not killed_this_tick(entity, ent_upd) and not acts_refused(entity)
            and not must_collapse(entity.biological.sleep_debt) and not (ent_upd is not None and ent_upd.moved_this_tick))


def _length(state: AuthoritativeState, entity: EntityState, target: ActionTarget) -> Tuple[str, int]:
    """The row taking from ``target`` runs on, and how many ticks this body needs."""
    if target.sort is TargetSort.NODE:
        node = state.resource_nodes[target.number]
        action_id = harvest_action_for(node.kind)
        return action_id, action_ticks(action_id, entity.attributes, node.required_ticks)
    action_id = _ROW_OF[target.sort]
    return action_id, action_ticks(action_id, entity.attributes)


def _refuse(state: AuthoritativeState, update: StateUpdate, entity: EntityState, target: ActionTarget, thing: _Thing) -> Optional[StateUpdate]:
    """``update`` with what the content or the body may not do counted, when the thing offers this body nothing it can carry; None when it may be taken."""
    if thing.items is None:
        node = state.resource_nodes.get(target.number)
        if node is not None and node.remaining_charges > 0:  # it yields, but not to this body
            counts = update.rejections_delta
            return replace(update, rejections_delta={**counts, CANNOT_GATHER_REJECTION_KEY: counts.get(CANNOT_GATHER_REJECTION_KEY, 0) + 1})
        return _name_unknown(state, update, entity, target)
    if InventoryService.can_add_items(entity.inventory, thing.items):
        return None
    if InventoryService.unknown_item_ids(thing.items):
        return note_unknown_item(update, state.tick, entity.id, target.number)
    return update


def _start(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate], turn: _Turn) -> StateUpdate:
    """Starts taking what the task asks for when the body may, and puts the new record on ``turn``. A request the thing gives nothing to is taken up, so the body decides anew."""
    target = requested_target(state, entity, ent_upd)
    thing = None if target is None else _find(state, update, entity, target)
    if target is None or thing is None or not _may_work(entity, ent_upd) or not has_arrived(_position(entity, ent_upd), thing.position):
        return update
    refused = _refuse(state, update, entity, target, thing)
    if refused is not None:
        turn.answered = True
        return refused
    action_id, length = _length(state, entity, target)
    row = action_row(action_id)
    if entity.stamina.current < row.stamina_per_tick * length:
        return update
    record = ActionRecord(action=action_id, target=target, since_tick=state.tick, until_tick=last_working_tick(state.tick, length))
    turn.price, turn.answered = row.stamina_per_tick, True
    if record.until_tick <= state.tick:  # an action of one tick ends in the tick it starts
        _end(state, turn, thing, row, target)
    else:
        turn.change = turn.change.merge(ActionUpdate(set_record=record))
    return update


@dataclass
class _Turn:
    """What one body's action comes to in this tick."""

    answered: bool  # its task's request is taken up: the task is emptied
    may_start: bool = True
    change: ActionUpdate = ActionUpdate()
    transfer: Optional[ResourceTransferIntent] = None
    price: float = 0.0
    chest: Optional[ChestUpdate] = None

    def applied_to(self, ent_upd: Optional[EntityUpdate], e_id: int) -> Optional[EntityUpdate]:
        """``ent_upd`` with this turn staged on it, or None when the turn changes nothing."""
        if self.change.is_noop() and not (self.answered or self.price):
            return None
        staged = ent_upd or EntityUpdate(entity_id=e_id)
        if not self.change.is_noop():
            staged = replace(staged, action=staged.action.merge(self.change) if staged.action else self.change)
        if self.answered:  # the record, not the task, says the body is at work
            staged = replace(staged, task=replace(staged.task or TaskUpdate(), work_kind_set="ENTITY_ACT", payload_set={}))
        if self.transfer is not None:
            staged = replace(staged, resource_transfers=[*staged.resource_transfers, self.transfer])
        if self.price:
            staged = staged.merge(EntityUpdate(entity_id=e_id, stamina_update=StaminaUpdate(current_delta=-self.price)))
        return staged


def _stop_or_end(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Tuple[StateUpdate, _Turn]:
    """The first two steps: the running action stops, ends or goes on. A body with none may start."""
    asked = STOP_ACTION_KEY in pending_task(entity, ent_upd)[1]
    record = entity.action
    if record is None or not gathering(entity):
        return update, _Turn(answered=asked, may_start=not asked)
    row = action_row(record.action)
    thing = _find(state, update, entity, record.target)
    reason = _stop_reason(state, entity, ent_upd, record, thing)
    if reason is not None:
        if reason is ActionClearReason.TARGET_GONE:
            update = _name_unknown(state, update, entity, record.target)
        return update, _Turn(answered=asked, may_start=reason is ActionClearReason.CHOSE_OTHER and not asked,
                             change=ActionUpdate(clear=True, clear_reason=reason))
    turn = _Turn(answered=requested_target(state, entity, ent_upd) == record.target, may_start=False, price=row.stamina_per_tick)
    if state.tick >= record.until_tick and thing is not None:
        turn.change = ActionUpdate(clear=True, clear_reason=ActionClearReason.FINISHED)
        _end(state, turn, thing, row, record.target)
        update = _name_unknown(state, update, entity, record.target)
    return update, turn


class BodyActionPhase:
    """Stops, ends and starts the actions of all bodies, in id order."""

    @staticmethod
    def run(state: AuthoritativeState, update: StateUpdate) -> StateUpdate:
        """``update`` with each body's record change, the paid stamina, the goods of an ended action and the emptied task of a taken request."""
        refined = dict(update.entity_updates)
        resets = 0
        for e_id in sorted(state.entities):
            entity = state.entities[e_id]
            ent_upd = refined.get(e_id)
            payload = pending_task(entity, ent_upd)[1]
            if not (gathering(entity) or STOP_ACTION_KEY in payload or payload.get("action") == "INTERACT"):
                continue
            update, turn = _stop_or_end(state, update, entity, ent_upd)
            if turn.may_start:
                update = _start(state, update, entity, ent_upd, turn)
            if turn.chest is not None:
                update = replace(update, chest_updates={**update.chest_updates, turn.chest.chest_id: turn.chest})
            if turn.change.clear_reason in _BROKEN_OFF:
                resets += 1
            staged = turn.applied_to(ent_upd, e_id)
            if staged is not None:
                refined[e_id] = staged

        counts = update.rejections_delta
        if resets:
            counts = {**counts, INTERACTION_RESET_KEY: counts.get(INTERACTION_RESET_KEY, 0) + resets}
        return replace(update, entity_updates=refined, rejections_delta=counts)
