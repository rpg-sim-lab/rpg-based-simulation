"""What one repair mends and costs (TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR): the sum on the game's own item values (iron sword 80, rusted sword 10, leather armour 25)."""
from __future__ import annotations

from dataclasses import replace
from typing import Dict

import pytest

from src.content.action_schema import MendSettingsDefinition
from src.content.actions import mend_settings
from src.core.builder import V2EntityBuilder
from src.core.state import EntityState, EquipSlot
from src.engine.mending import mend_sum

HAND, TORSO, HEAD = EquipSlot.MAIN_HAND, EquipSlot.TORSO, EquipSlot.HEAD


def _body(worn: Dict[EquipSlot, float], **slots: str) -> EntityState:
    one = V2EntityBuilder(1).kind("human").location(0.0, 0.0).build()
    items = {EquipSlot[name]: item_id for name, item_id in slots.items()}
    return replace(one, equipment=replace(one.equipment, slots=items, durability=worn))


def _settings(**changes: object) -> MendSettingsDefinition:
    return mend_settings().model_copy(update=changes)


@pytest.mark.parametrize(("slot", "item_id", "durability", "price"), [
    (HAND, "iron_sword", 30.0, 28), (HAND, "rusted_sword", 0.0, 5), (TORSO, "leather_armor", 0.0, 12),
])
def test_a_full_mend_costs_the_share_of_the_pieces_value(slot: EquipSlot, item_id: str, durability: float, price: int) -> None:
    mend = mend_sum(_body({slot: durability}, **{slot.name: item_id}), 1000, _settings())

    assert (mend.points, mend.price) == (((slot, 100.0 - durability),), price)


def test_the_weapon_is_mended_first_then_the_most_worn() -> None:
    body = _body({HAND: 90.0, TORSO: 60.0, HEAD: 20.0}, MAIN_HAND="iron_sword", TORSO="leather_armor", HEAD="leather_armor")

    assert [slot for slot, _ in mend_sum(body, 1000, _settings()).points] == [HAND, HEAD, TORSO]


def test_the_last_piece_is_mended_in_part_as_far_as_the_coin_goes() -> None:
    body = _body({HAND: 30.0, TORSO: 0.0}, MAIN_HAND="iron_sword", TORSO="leather_armor")

    mend = mend_sum(body, 14, _settings())

    assert (mend.points, mend.price) == (((HAND, 35.0),), 14)


def test_a_small_mend_costs_the_least_price() -> None:
    assert mend_sum(_body({HAND: 99.0}, MAIN_HAND="rusted_sword"), 10, _settings()).price == 1
    assert mend_sum(_body({HAND: 30.0}, MAIN_HAND="iron_sword"), 100, _settings(least_price=40)).price == 40


@pytest.mark.parametrize("budget", [0, -3])
def test_no_coin_mends_nothing(budget: int) -> None:
    assert mend_sum(_body({HAND: 30.0}, MAIN_HAND="iron_sword"), budget, _settings()) is None


def test_an_empty_slot_and_a_whole_piece_are_left_alone() -> None:
    body = _body({HAND: 100.0, HEAD: 10.0}, MAIN_HAND="iron_sword")

    assert mend_sum(body, 1000, _settings()) is None
