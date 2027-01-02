"""TCK-20270102-CHANGING-GEAR-TAKES-TIME, the parts every timed act shares: the goods taken from a thing in one tick, the reason a thing gives when it is not open, the typed
effects of a transfer, and for each action row whether stamina comes back while it runs."""
from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401
from src.content.common_knowledge_seed import warmed_catalog
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.conservation import ResourceTransactionResolver
from src.core.models.world_records import CorpseState
from src.core.state import (
    AuthoritativeState,
    BuildingState,
    EquipSlot,
    InventoryComponent,
    ItemStack,
)
from src.core.updates import (
    BiologicalUpdate,
    EquipmentUpdate,
    ResourceTransferIntent,
    StateUpdate,
)
from src.engine.action_apply import stamina_comes_back
from src.engine.apply import ApplyPath
from src.engine.economy import ResourceTransactionSystem
from src.engine.pipeline_phases.body_actions import BodyActionPhase

TICK, CORPSE, SMITH = 100, 50, 9


def _body(e_id, *, slots=16, action=None):
    one = (V2EntityBuilder(e_id).kind("human").location(2.0, 2.0).combat(hp=100, max_hp=100, readiness=40.0).lifecycle(active=True).build())
    return replace(one, inventory=InventoryComponent(max_slots=slots), action=action)


def _looting(since):
    return ActionRecord("loot", ActionTarget(TargetSort.CORPSE, CORPSE), since_tick=since, until_tick=TICK)


def test_a_second_looter_of_the_tick_gets_what_the_first_left_and_nothing_is_made_or_lost():
    corpse = CorpseState(id=CORPSE, original_entity_id=77, position=(2.0, 2.0), items=[ItemStack("wood", 2), ItemStack("stone", 3)], decay_tick=TICK + 100, gold=7)
    first, second = _body(1, slots=1, action=_looting(TICK - 9)), _body(2, action=_looting(TICK - 8))
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: first, 2: second}, corpses={CORPSE: corpse})

    update = ResourceTransactionSystem.resolve_all(state, BodyActionPhase.run(state, StateUpdate()))
    after = ApplyPath.apply_generation(state, update)

    held = {e_id: {s.item_id: s.quantity for s in after.entities[e_id].inventory.items} for e_id in (1, 2)}
    assert held == {1: {"stone": 3}, 2: {"wood": 2}}
    assert (after.entities[1].inventory.gold, after.entities[2].inventory.gold) == (7, 0)
    assert CORPSE not in after.corpses


@pytest.mark.parametrize("target,functional,key", [
    (ActionTarget(TargetSort.BUILDING, SMITH), False, "ACTION_PLACE_CLOSED"),
    (ActionTarget(TargetSort.SELF, 1), True, "ACTION_SOURCE_MISSING"),
], ids=["the_smith_closes", "the_kit_is_gone"])
def test_what_stops_giving_says_its_own_reason(target, functional, key):
    body = _body(1, action=ActionRecord("repair", target, since_tick=TICK - 5, until_tick=TICK + 30))
    smith = BuildingState(id=SMITH, kind="blacksmith", position=(2, 3), functional=functional, inventory=InventoryComponent())
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: body}, buildings={SMITH: smith})

    assert dict(BodyActionPhase.run(state, StateUpdate()).rejections_delta)[key] == 1


@pytest.mark.parametrize("source_kind", ["CARRIED_FOOD", "CORPSE_FOOD"])
def test_a_meal_with_two_effects_lands_both(source_kind):
    corpse = CorpseState(id=CORPSE, original_entity_id=77, position=(2.0, 2.0), items=[ItemStack("raw_meat", 1)], decay_tick=TICK + 100)
    body = replace(_body(1), inventory=InventoryComponent(items=[ItemStack("raw_meat", 1)]))
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: body}, corpses={CORPSE: corpse})
    intent = ResourceTransferIntent(source_id=CORPSE if source_kind == "CORPSE_FOOD" else 1, source_kind=source_kind, transfer_kind="EAT",
                                    items_remove=[ItemStack("raw_meat", 1)], biological_upd=BiologicalUpdate(hunger_delta=-10.0),
                                    equipment_upd=EquipmentUpdate(durability_delta={EquipSlot.MAIN_HAND: 1.0}))

    result = ResourceTransactionResolver.resolve(state, body, intent, reservations={})

    assert result.accepted and result.biological_update.hunger_delta == -10.0
    assert result.equipment_update.durability_delta == {EquipSlot.MAIN_HAND: 1.0}


#: Whether stamina comes back to a body with an empty readiness bar while the row runs. Every row of the catalog stands here.
_STAMINA_COMES_BACK = {
    "harvest_heavy": False, "harvest_light": True, "pick_up": True, "loot": True, "paid_shift": False, "repair": True, "blow": False,
    "put_on_weapon": True, "put_on_armour": True, "eat": True,
}


def test_every_action_row_has_its_stamina_answer():
    assert set(_STAMINA_COMES_BACK) == set(warmed_catalog().action_rows)


@pytest.mark.parametrize("row", sorted(_STAMINA_COMES_BACK))
def test_stamina_comes_back_by_the_row(row):
    record = ActionRecord(row, ActionTarget(TargetSort.SELF, 1), since_tick=0, until_tick=5)

    assert stamina_comes_back(record, 0.0, asleep=False) is _STAMINA_COMES_BACK[row]
