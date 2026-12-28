"""TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH through the real tick: at a full shop no sale is made and no coin or goods move;
the control, the same scene with room, sells."""
from __future__ import annotations

from dataclasses import replace

import pytest

from tests.helpers import act_proposal_scenes as S
from tests.helpers.entities import stack

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("scenario"), pytest.mark.parametrize("route", S.ROUTES)]

TICKS = 20
GOLD = 200


def _run(route, monkeypatch, *, full: bool):
    st, bid, eid = S.service_scene("shop", "SELL", gold=GOLD, items=[stack("iron_ore", 3)])
    if full:
        shop = st.buildings[bid]
        shelves = replace(shop.inventory, items=[stack("leather_armor", 1)], max_slots=1)
        st = replace(st, buildings={**st.buildings, bid: replace(shop, inventory=shelves)})
    rec = S.Recorder().install(monkeypatch)
    after = S.tick(st, route, ticks=TICKS)._state
    sales = [r for r in rec.accepted_for(eid) if r["source_kind"] == "SHOP_SELL"]
    return st.buildings[bid], after.buildings[bid], after.entities[eid], sales


def test_a_full_shop_moves_nothing(route, monkeypatch):
    before, shop, body, sales = _run(route, monkeypatch, full=True)

    assert not sales
    assert sum(s.quantity for s in body.inventory.items if s.item_id == "iron_ore") == 3
    assert (shop.inventory.gold, shop.inventory.items) == (before.inventory.gold, before.inventory.items)


def test_control_a_shop_with_room_buys(route, monkeypatch):
    before, shop, body, sales = _run(route, monkeypatch, full=False)

    assert len(sales) == 1
    assert sum(s.quantity for s in body.inventory.items if s.item_id == "iron_ore") == 0
    assert shop.inventory.gold < before.inventory.gold
