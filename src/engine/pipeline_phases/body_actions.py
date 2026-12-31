"""The one place where a body's action stops, ends and starts (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING), run after this tick's walks and blows.

Bodies by id, and for each: stop, end, start. A body whose action ended, or was stopped by anything but its own choice, starts nothing in the same tick. Today it gathers from resource
nodes (the ``take`` sort on a node); a new sort is a new entry of ``_ENDINGS``. The record itself is written by the apply step only; this stages ``ActionUpdate``."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Callable, Dict, Mapping, Optional, Tuple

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
    EntityUpdate,
    ResourceTransferIntent,
    StaminaUpdate,
    TaskUpdate,
)
from src.engine.appraisal import can_gather_item
from src.engine.interaction import CANNOT_GATHER_REJECTION_KEY, note_unknown_item
from src.engine.killed_this_tick import killed_this_tick
from src.engine.pipeline_phases.actor_validity import acts_refused
from src.engine.sleep_debt import SLEEP_ACTIONS, must_collapse

if TYPE_CHECKING:
    from src.content.action_schema import ActionRowDefinition
    from src.core.state import AuthoritativeState, EntityState, ResourceNodeState
    from src.core.updates import StateUpdate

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


def requested_node(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> Optional[int]:
    """The resource node the body's task asks to gather from, or None. A request the router refused asks for nothing."""
    work_kind, payload = pending_task(entity, ent_upd)
    if work_kind != "ENTITY_ACT" or payload.get("action") != "INTERACT" or payload.get("outcome") == "FAILURE":
        return None
    target = payload.get("target_id")
    return target if target in state.resource_nodes else None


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
    if work_kind == "ENTITY_ACT" and payload.get("action") == "INTERACT" and payload.get("target_id") == record.target.number:
        return None
    if payload.get("action") in SLEEP_ACTIONS and must_collapse(entity.biological.sleep_debt):
        return ActionClearReason.COLLAPSED
    return ActionClearReason.CHOSE_OTHER


def _stop_reason(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate], record: ActionRecord,
                 row: ActionRowDefinition) -> Optional[ActionClearReason]:
    """Why the running action stops this tick, or None."""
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
    node = state.resource_nodes.get(record.target.number)
    if node is None or node.remaining_charges <= 0 or not can_gather_item(entity, node.yields_item):
        return ActionClearReason.TARGET_GONE
    moved = ent_upd is not None and ent_upd.moved_this_tick
    if moved or not has_arrived(_position(entity, ent_upd), node.position):
        return ActionClearReason.OUT_OF_REACH
    if not InventoryService.can_add_items(entity.inventory, [ItemStack(node.yields_item, 1)]):
        return ActionClearReason.BAG_FULL
    return None


def _take_from_node(state: AuthoritativeState, record: ActionRecord) -> ResourceTransferIntent:
    """The ``take`` ending on a node: one of its yield, through the transfer resolver."""
    node = state.resource_nodes[record.target.number]
    return ResourceTransferIntent(source_id=node.id, source_kind="NODE", items_add=[ItemStack(node.yields_item, 1)], transfer_kind="AUTO")


#: The stop reasons counted as a broken-off interaction.
_BROKEN_OFF = (ActionClearReason.HIT, ActionClearReason.OUT_OF_REACH, ActionClearReason.CHOSE_OTHER)

#: How an action ends, by its row's sort.
_ENDINGS: Dict[str, Callable[["AuthoritativeState", ActionRecord], ResourceTransferIntent]] = {"take": _take_from_node}


def _start(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate],
           node: ResourceNodeState) -> Tuple[StateUpdate, Optional[ActionRecord]]:
    """The record a request for ``node`` starts, or None when it may not start now. What the content or the body may not do is counted."""
    if (not entity.combat.alive or not entity.lifecycle.active or killed_this_tick(entity, ent_upd) or acts_refused(entity)
            or must_collapse(entity.biological.sleep_debt) or (ent_upd is not None and ent_upd.moved_this_tick)):
        return update, None
    if not has_arrived(_position(entity, ent_upd), node.position) or node.remaining_charges <= 0:
        return update, None
    if not can_gather_item(entity, node.yields_item):
        counts = update.rejections_delta
        return replace(update, rejections_delta={**counts, CANNOT_GATHER_REJECTION_KEY: counts.get(CANNOT_GATHER_REJECTION_KEY, 0) + 1}), None
    yields = [ItemStack(node.yields_item, 1)]
    if not InventoryService.can_add_items(entity.inventory, yields):
        if InventoryService.unknown_item_ids(yields):
            update = note_unknown_item(update, state.tick, entity.id, node.id)
        return update, None
    action_id = harvest_action_for(node.kind)
    length = action_ticks(action_id, entity.attributes, node.required_ticks)
    if entity.stamina.current < action_row(action_id).stamina_per_tick * length:
        return update, None
    record = ActionRecord(action=action_id, target=ActionTarget(TargetSort.NODE, node.id), since_tick=state.tick,
                          until_tick=last_working_tick(state.tick, length))
    return update, record


@dataclass
class _Turn:
    """What one body's action comes to in this tick."""

    answered: bool  # its task's request is taken up: the task is emptied
    may_start: bool = True
    change: ActionUpdate = ActionUpdate()
    transfer: Optional[ResourceTransferIntent] = None
    price: float = 0.0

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


def _stop_or_end(state: AuthoritativeState, entity: EntityState, ent_upd: Optional[EntityUpdate]) -> _Turn:
    """The first two steps: the running action stops, ends or goes on. A body with none may start."""
    asked = STOP_ACTION_KEY in pending_task(entity, ent_upd)[1]
    record = entity.action
    if record is None or not gathering(entity):
        return _Turn(answered=asked, may_start=not asked)
    row = action_row(record.action)
    reason = _stop_reason(state, entity, ent_upd, record, row)
    if reason is not None:
        return _Turn(answered=asked, may_start=reason is ActionClearReason.CHOSE_OTHER and not asked,
                     change=ActionUpdate(clear=True, clear_reason=reason))
    turn = _Turn(answered=requested_node(state, entity, ent_upd) == record.target.number, may_start=False, price=row.stamina_per_tick)
    if state.tick >= record.until_tick:
        turn.change = ActionUpdate(clear=True, clear_reason=ActionClearReason.FINISHED)
        turn.transfer = _ENDINGS[row.sort](state, record)
    return turn


def _start_request(state: AuthoritativeState, update: StateUpdate, entity: EntityState, ent_upd: Optional[EntityUpdate], turn: _Turn) -> StateUpdate:
    """The third step: the node the task asks for starts when the body may. Puts the new record on ``turn``."""
    node_id = requested_node(state, entity, ent_upd)
    if not turn.may_start or node_id is None:
        return update
    update, record = _start(state, update, entity, ent_upd, state.resource_nodes[node_id])
    if record is None:
        return update
    row = action_row(record.action)
    turn.price, turn.answered = row.stamina_per_tick, True
    if record.until_tick <= state.tick:  # an action of one tick ends in the tick it starts
        turn.transfer = _ENDINGS[row.sort](state, record)
    else:
        turn.change = turn.change.merge(ActionUpdate(set_record=record))
    return update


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
            turn = _stop_or_end(state, entity, ent_upd)
            update = _start_request(state, update, entity, ent_upd, turn)
            if turn.change.clear_reason in _BROKEN_OFF:
                resets += 1
            staged = turn.applied_to(ent_upd, e_id)
            if staged is not None:
                refined[e_id] = staged

        counts = update.rejections_delta
        if resets:
            counts = {**counts, INTERACTION_RESET_KEY: counts.get(INTERACTION_RESET_KEY, 0) + resets}
        return replace(update, entity_updates=refined, rejections_delta=counts)
