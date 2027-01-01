"""TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR: the offer a body reads before it sets out to buy better gear."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.cognition import KnownPlace, PlaceSign, RefusalPurpose
from src.core.models.inventory import EquipSlot, ItemStack
from src.core.state import AuthoritativeState
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)
from src.engine import gear_offer as gear_offer_module
from src.engine.gear_offer import better_gear, gear_offer
from src.engine.known_places import with_known_places
from src.engine.shop import list_price

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

RESERVE = 20


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository("data/content")
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _shop(refused: int | None = None) -> KnownPlace:
    place = KnownPlace("building:1", "shop", (20.0, 20.0), 1, PlaceSign(open=True))
    return place.with_refusal(RefusalPurpose.TRADE_OR_WORK, refused)


def _body(*bag: str, gold: int = 500, kind: str = "human", worn: dict | None = None, knows: tuple = (_shop(),)):
    body = V2EntityBuilder(1).kind(kind).location(10.0, 10.0).build()
    body = replace(body, equipment=replace(body.equipment, slots=worn or {}),
                   inventory=replace(body.inventory, gold=gold, items=[ItemStack(item, 1) for item in bag]))
    return with_known_places(body, list(knows), 8) if knows else body


def _offer(body, reserve: int = RESERVE):
    return gear_offer(AuthoritativeState(tick=100, seed=1, entities={body.id: body}), body, reserve)


def _better(body) -> set[str]:
    return {find.item_id for find in better_gear(body)}


def test_a_body_with_coin_and_a_known_shop_is_offered_an_item_at_its_list_price() -> None:
    find = _offer(_body())

    assert find is not None and find.gain > 0
    assert find.price == list_price(find.item_id) <= 500 - RESERVE


def test_the_price_must_fit_above_the_reserve() -> None:
    cheapest = min(find.price for find in better_gear(_body()))

    assert _offer(_body(gold=cheapest + RESERVE)) is not None
    assert _offer(_body(gold=cheapest + RESERVE - 1)) is None
    assert _offer(_body(gold=RESERVE)) is None


def test_a_body_that_knows_no_shop_gets_no_offer() -> None:
    assert _offer(_body(knows=())) is None


def test_a_shop_that_refused_to_buy_is_still_a_place_to_buy_and_one_that_does_not_serve_the_body_is_not(monkeypatch) -> None:
    body = _body(knows=(_shop(refused=100),))

    assert _offer(body) is not None

    monkeypatch.setattr(gear_offer_module, "sign_serves", lambda entity, sign: False)   # before setting out, the holder is the one last seen (TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE)
    assert _offer(body) is None


def test_a_body_that_keeps_no_coin_gets_no_offer() -> None:
    assert _offer(_body(kind="wolf")) is None


def test_a_worn_or_a_carried_item_is_not_offered_again_nor_anything_below_it() -> None:
    worn = _better(_body(worn={EquipSlot.MAIN_HAND: "iron_sword"}))
    carried = _better(_body("iron_sword"))

    assert worn == carried
    assert not {"iron_sword", "rusted_sword"} & carried
    assert "iron_sword" in _better(_body(worn={EquipSlot.MAIN_HAND: "rusted_sword"}))


def test_a_shorter_reach_is_counted_against_a_weapon_for_an_archer() -> None:
    sword = next(find.gain for find in better_gear(_body()) if find.item_id == "iron_sword")
    archer = _body()
    archer = replace(archer, combat=replace(archer.combat, base_range=3))

    assert next((find.gain for find in better_gear(archer) if find.item_id == "iron_sword"), 0.0) < sword


def test_a_body_whose_bag_has_no_room_does_not_set_out() -> None:
    body = _body()
    full = replace(body, inventory=replace(body.inventory, max_slots=0))

    assert _offer(body) is not None and _offer(full) is None
