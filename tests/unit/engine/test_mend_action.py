"""Mending is an action of 40 ticks (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR): ticks of `BodyActionPhase` on a body, a smith or a kit, and what the resolver makes of the end."""
from dataclasses import replace

import pytest

from src.content.actions import action_row
from src.core.action_record import (
    ActionClearReason,
    ActionRecord,
    ActionTarget,
    TargetSort,
)
from src.core.builder import V2EntityBuilder
from src.core.conservation import ResourceTransactionResolver
from src.core.enums import Faction, ReasonCode
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EquipSlot,
    InventoryComponent,
    ItemStack,
)
from src.core.updates import (
    CombatUpdate,
    EntityUpdate,
    EquipmentUpdate,
    StateUpdate,
    TaskUpdate,
)
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases import body_actions
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.tactical_rest import UNDER_BLOWS_KEY
from src.progression.leveling import LevelingService

BODY, SMITH, FOE, TICK = 1, 9, 2, 100
HAND, TORSO = EquipSlot.MAIN_HAND, EquipSlot.TORSO
AT_SMITH = ActionTarget(TargetSort.BUILDING, SMITH)
WITH_KIT = ActionTarget(TargetSort.SELF, BODY)
_ASK = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "REPAIR", "target_id": SMITH})
_ASK_KIT = TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "REPAIR"})


def _body(*, worn=30.0, gold=100, kit=False, item="iron_sword"):
    one = (V2EntityBuilder(BODY).kind("human").properties({"species_id": "human"}).identity(faction=Faction.HERO_GUILD).location(2.0, 2.0)
           .combat(hp=100, max_hp=100, readiness=40.0).inventory(gold=gold, items=[ItemStack("repair_kit", 1)] if kit else []).lifecycle(active=True).build())
    return replace(one, equipment=replace(one.equipment, slots={HAND: item}, durability={HAND: worn}))


def _smith(functional=True):
    return BuildingState(id=SMITH, kind="blacksmith", position=(2, 3), functional=functional, inventory=InventoryComponent(gold=0))


def _state(body=None, *, record=None, tick=TICK, smith=None, others=()):
    body = _body() if body is None else body
    if record is not None:
        body = replace(body, action=record)
    entities = {body.id: body, **{o.id: o for o in others}}
    return AuthoritativeState(tick=tick, seed=1, entities=entities, buildings={SMITH: smith or _smith()})


def _record(target=AT_SMITH, *, until=TICK + 10):
    return ActionRecord("repair", target, since_tick=until - 39, until_tick=until)


def _run(state, **entity_update):
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, **entity_update)} if entity_update else {})
    return BodyActionPhase.run(state, update)


def _turn(state, **entity_update):
    return _run(state, **entity_update).entity_updates.get(BODY)


def _resolve(state, intent, **held):
    body = state.entities[BODY]
    return ResourceTransactionResolver.resolve(state, replace(body, **held), intent, reservations={})


@pytest.mark.parametrize("ask,target,body", [(_ASK, AT_SMITH, _body()), (_ASK_KIT, WITH_KIT, _body(gold=0, kit=True))], ids=["smith", "kit"])
def test_asking_starts_forty_ticks_of_mending_and_takes_nothing(ask, target, body):
    turn = _turn(_state(body), task=ask)

    record = turn.action.set_record
    assert (record.action, record.target, record.since_tick, record.until_tick) == ("repair", target, TICK, TICK + 39)
    assert not turn.resource_transfers and turn.equipment is None and turn.stamina_update is None, "no price in stamina, and the bar waits"
    assert turn.task.payload_set == {}


def test_the_last_tick_pays_the_smith_and_mends_with_one_transfer():
    state = _state(record=_record(until=TICK))
    turn = _turn(state)
    (intent,) = turn.resource_transfers

    assert turn.action.clear_reason is ActionClearReason.FINISHED
    assert (intent.source_id, intent.gold_cost, intent.requires_payee, intent.transaction_id) == (SMITH, 28, True, f"mend:{BODY}:{SMITH}:{TICK - 39}")
    result = _resolve(state, intent)
    assert result.accepted and result.inventory_update.gold_delta == -28 and result.building_update.inventory.gold_delta == 28
    assert result.equipment_update.durability_delta == {HAND: 70.0}


def test_the_last_tick_of_a_kit_repair_uses_the_kit_up_and_mends_every_piece():
    body = _body(gold=0, kit=True)
    body = replace(body, equipment=replace(body.equipment, slots={HAND: "iron_sword", TORSO: "leather_armor"}, durability={HAND: 30.0, TORSO: 0.0}))
    state = _state(body, record=_record(WITH_KIT, until=TICK))
    (intent,) = _turn(state).resource_transfers

    result = _resolve(state, intent)

    assert result.accepted and [(s.item_id, s.quantity) for s in result.inventory_update.items_remove] == [("repair_kit", 1)]
    assert result.inventory_update.gold_delta == 0 and result.equipment_update.durability_delta == {HAND: 70.0, TORSO: 100.0}


@pytest.mark.parametrize("target,body", [(AT_SMITH, _body()), (WITH_KIT, _body(kit=True))], ids=["coin_gone", "kit_gone"])
def test_what_pays_is_gone_in_the_same_tick_and_nothing_is_mended(target, body):
    state = _state(body, record=_record(target, until=TICK))
    (intent,) = _turn(state).resource_transfers

    result = _resolve(state, intent, inventory=InventoryComponent(gold=3))

    assert not result.accepted and result.equipment_update is None
    assert result.reason is (ReasonCode.ACTION_EXHAUSTION if target is AT_SMITH else ReasonCode.INSUFFICIENT_RESOURCES)


def test_wear_of_the_last_tick_stays_on_the_mended_piece():
    state = _state(record=_record(until=TICK))
    (intent,) = _turn(state).resource_transfers
    worn = EquipmentUpdate(durability_delta={HAND: -1.0}).merge(_resolve(state, intent).equipment_update)

    after = ApplyPath._apply_entity_update(state.entities[BODY], EntityUpdate(entity_id=BODY, equipment=worn))

    assert after.equipment.durability[HAND] == 99.0


def test_a_sword_mended_from_nothing_gives_its_attack_back_when_the_mend_is_applied():
    body = _body(worn=0.0)
    broken = LevelingService.recalculate_combat_stats(body.attributes, body.equipment)["atk"]

    after = ApplyPath._apply_entity_update(body, EntityUpdate(entity_id=BODY, equipment=EquipmentUpdate(durability_delta={HAND: 100.0})))

    assert after.equipment.durability[HAND] == 100.0 and after.combat.atk > broken


@pytest.mark.parametrize("change,reason", [
    ({"combat": CombatUpdate(damage_taken=10)}, ActionClearReason.HIT),
    ({"task": TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "EAT"})}, ActionClearReason.CHOSE_OTHER),
    ({"task": _ASK_KIT}, ActionClearReason.CHOSE_OTHER),
    ({"new_position": (7.0, 7.0), "moved_this_tick": True}, ActionClearReason.OUT_OF_REACH),
    ({"combat": CombatUpdate(alive_set=False, hp_delta=-100)}, ActionClearReason.DIED),
], ids=["hit", "other_choice", "the_kit_instead", "step_away", "death"])
def test_a_stop_ends_it_with_nothing_mended_or_paid_also_in_the_last_tick(change, reason):
    turn = _turn(_state(record=_record(until=TICK)), **change)

    assert turn.action.clear_reason is reason and not turn.resource_transfers and turn.equipment is None


@pytest.mark.parametrize("state", [
    _state(record=_record(), smith=_smith(functional=False)),
    _state(record=_record(WITH_KIT)),
], ids=["smith_shut", "kit_gone"])
def test_a_shut_smith_or_a_lost_kit_stops_it(state):
    assert _turn(state).action.clear_reason is ActionClearReason.TARGET_GONE


@pytest.mark.parametrize("body,ask,key", [
    (_body(gold=20), _ASK, "MEND_NO_COIN"),
    (_body(worn=100.0), _ASK, "MEND_NOTHING_TO_MEND"),
    (_body(worn=100.0, kit=True), _ASK_KIT, "MEND_NOTHING_TO_MEND"),
    (_body(), _ASK_KIT, None),
], ids=["only_the_kept_back_coin", "whole", "whole_with_kit", "no_kit"])
def test_a_repair_that_would_give_nothing_does_not_start_and_says_why(body, ask, key):
    out = _run(_state(body), task=ask)
    turn = out.entity_updates[BODY]

    assert turn.action is None and turn.task.payload_set == {}
    assert dict(out.rejections_delta) == ({} if key is None else {key: 1})


@pytest.mark.parametrize("gold,worn,key", [(20, 30.0, "MEND_NO_COIN"), (100, 100.0, "MEND_NOTHING_TO_MEND")], ids=["coin_gone", "nothing_left"])
def test_the_sum_is_made_anew_at_the_end_and_counts_why_it_gives_nothing(gold, worn, key):
    out = _run(_state(_body(gold=gold, worn=worn), record=_record(until=TICK)))
    turn = out.entity_updates[BODY]

    assert turn.action.clear_reason is ActionClearReason.FINISHED and not turn.resource_transfers
    assert out.rejections_delta[key] == 1


def test_a_piece_swapped_meanwhile_is_the_one_mended_and_charged():
    state = _state(_body(item="rusted_sword", worn=0.0), record=_record(until=TICK))

    (intent,) = _turn(state).resource_transfers

    assert intent.gold_cost == 5 and intent.equipment_upd.durability_delta == {HAND: 100.0}


def test_an_old_held_repair_with_no_target_is_a_kit_request():
    body = replace(_body(kit=True), task=replace(_body().task, work_kind="ENTITY_ACT", payload={"action": "REPAIR"}))

    assert _turn(_state(body)).action.set_record.target == WITH_KIT


def _striker():
    foe = (V2EntityBuilder(FOE).kind("goblin").identity(faction=Faction.MONSTER_HORDE).location(3.0, 2.0)
           .combat(hp=20, max_hp=20, atk=1, attack_range=1).lifecycle(active=True).build())
    body = _body(kit=True)
    return replace(body, combat=replace(body.combat, last_hit_tick=TICK - 1, last_hit_attackers=(FOE,))), foe


@pytest.mark.parametrize("ask", [_ASK, _ASK_KIT], ids=["smith", "kit"])
def test_it_does_not_start_under_blows(ask):
    body, foe = _striker()
    out = _run(_state(body, others=(foe,)), task=ask)

    assert out.entity_updates[BODY].action is None and out.entity_updates[BODY].task.payload_set == {}
    assert out.rejections_delta == {UNDER_BLOWS_KEY: 1}


def test_a_foe_out_of_its_reach_does_not_keep_it_from_starting():
    body, foe = _striker()
    far = replace(foe, navigation=replace(foe.navigation, position=(8.0, 2.0)))

    assert _turn(_state(body, others=(far,)), task=_ASK).action.set_record is not None


def test_a_row_that_does_not_name_under_blows_starts_under_blows(monkeypatch):
    monkeypatch.setattr(body_actions, "action_row", lambda action_id: action_row(action_id).model_copy(update={"not_begun": []}))
    body, foe = _striker()

    assert _turn(_state(body, others=(foe,)), task=_ASK).action.set_record is not None
