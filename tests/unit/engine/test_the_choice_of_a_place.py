"""TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE: the choice of a known place reads what the door said. The inn for a meal is the nearest one that is not refused for a meal and lies inside the
body's range; a shop to sell or buy at and a place to work at are judged by the holder as last seen; the search's first step skips a known place that refused the body or shows nothing that can help it now."""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Optional

import pytest

from src.ai.goals.opening_steps import _nearest_known_settlement_place
from src.ai.goals.ways import inn_in_reach
from src.content.perception_settings import perception_settings
from src.core.cognition import KnownPlace, PlaceRefusal, PlaceSign, RefusalPurpose
from src.core.enums import Faction
from src.core.state import BuildingState, InventoryComponent, ItemStack, RegionState
from src.engine.gear_offer import ShopQuery, known_gear_shop
from src.engine.known_places import (
    known_sale_place,
    known_work_place,
    with_known_places,
)
from src.engine.work_shift import meal_position_after
from tests.unit.engine.test_earn_shift import (  # noqa: F401  (_consumers: the module's autouse content fixture)
    _consumers,
    _inn,
    _state,
    _worker,
)
from tests.unit.kernel.test_executor_context_parity import _packet
from tests.unit.kernel.test_executor_context_parity import _state as _packet_state

NOW = 500
NEAR, FAR = (25.0, 10.0), (8.0, 10.0)
HOSTILE = Faction(1).name.lower()  # a holder that is hostile to a town body
MEAL, SELL, WORK, BED = RefusalPurpose.MEAL, RefusalPurpose.SELL, RefusalPurpose.WORK, RefusalPurpose.BED


def _known(bid: int, kind: str, pos: tuple, sign: PlaceSign = PlaceSign(), *refusals: PlaceRefusal) -> KnownPlace:
    return KnownPlace(f"building:{bid}", kind, pos, 1, sign, refusals=refusals)


def _human(gold: int = 5, goods: int = 0, hunger: float = 60.0, pos: tuple = (20.0, 10.0), **bio: float) -> Any:
    body = _worker(hunger=hunger, gold=gold, pos=pos)
    items = [ItemStack("wood", goods)] if goods else []
    return replace(body, inventory=replace(body.inventory, items=items), biological=replace(body.biological, **bio))


def _leashed(body: Any) -> Any:
    return replace(body, navigation=replace(body.navigation, home_position=(10.0, 10.0), leash_radius=12))


# ── the inn for a meal ───────────────────────────────────────────────────────

def _two_inns(body: Any, near_refusal: Optional[PlaceRefusal] = None) -> tuple:
    """(the body knowing both inns, the state): inn 20 five tiles away at NEAR, inn 21 twelve tiles away at FAR."""
    refusals = (near_refusal,) if near_refusal else ()
    body = with_known_places(body, [_known(20, "inn", NEAR, PlaceSign(serves=("EAT",)), *refusals), _known(21, "inn", FAR, PlaceSign(serves=("EAT",)))], 8)
    return body, _state(body, _inn(pos=NEAR, bid=20), _inn(pos=FAR, bid=21))


@pytest.mark.parametrize("leashed,refusal,expected", [
    (False, None, NEAR),                                  # the control
    (True, None, FAR),                                    # the near one is outside the home range
    (False, PlaceRefusal(MEAL, NOW - 1), FAR),            # the near one refused a meal
    (False, PlaceRefusal(BED, NOW - 1), NEAR),            # a refused bed bars no meal
    (False, PlaceRefusal(MEAL, NOW - 100_000), NEAR),     # the recheck time is over
])
def test_the_inn_for_a_meal_is_the_nearest_usable_one_for_the_way_and_for_the_wage(leashed: bool, refusal: Optional[PlaceRefusal], expected: tuple) -> None:
    """One inn for the way to a meal and for the sum "do I reach the meal alive"."""
    body = _leashed(_human()) if leashed else _human()
    body, state = _two_inns(body, refusal)
    assert inn_in_reach(body, state).position == expected
    assert meal_position_after(state, body.navigation.position, body) == expected


def test_no_usable_inn_is_none() -> None:
    """Both refused: no way to a meal and no meal after the wage."""
    refusal = PlaceRefusal(MEAL, NOW - 1)
    body = with_known_places(_human(), [_known(20, "inn", NEAR, PlaceSign(), refusal)], 8)
    state = _state(body, _inn(pos=NEAR, bid=20))
    assert inn_in_reach(body, state) is None
    assert meal_position_after(state, NEAR, body) is None


def test_the_inn_choice_is_the_same_on_a_worker_packet() -> None:
    """The refusal is on the body's own record and the tick is on the packet."""
    state = _packet_state()
    state = replace(state, buildings={20: _inn(pos=NEAR, bid=20), 21: _inn(pos=FAR, bid=21)})
    refused = _known(20, "inn", NEAR, PlaceSign(), PlaceRefusal(MEAL, int(state.tick)))
    subject = with_known_places(state.entities[1], [refused, _known(21, "inn", FAR)], 8)
    state = replace(state, entities={**state.entities, 1: subject})
    packet = _packet(state)
    assert meal_position_after(state, NEAR, subject) == meal_position_after(packet, NEAR, packet.subject) == FAR


# ── the holder as last seen ──────────────────────────────────────────────────

def _shops(near_holder: Optional[str]) -> Any:
    sign = PlaceSign(serves=("BUY", "SELL"), work_offered=True)
    return with_known_places(_human(), [_known(20, "shop", NEAR, replace(sign, holder=near_holder)), _known(21, "shop", FAR, sign)], 8)


def _chosen(state: Any, body: Any) -> tuple:
    """(the place to sell at, the place to work at, the shop to buy gear at)."""
    return tuple(p.place_id for p in (known_sale_place(state, body), known_work_place(state, body), known_gear_shop(state, body, ShopQuery())))


@pytest.mark.parametrize("near_holder,expected", [(None, "building:20"), (HOSTILE, "building:21")])
def test_a_shop_is_judged_by_the_holder_as_last_seen(near_holder: Optional[str], expected: str) -> None:
    """The present holder of the ground is not read from afar; a holder seen to be hostile bars the walk."""
    body = _shops(near_holder)
    shops = [BuildingState(id=bid, kind="shop", position=pos, functional=True, inventory=InventoryComponent(gold=100)) for bid, pos in ((20, NEAR), (21, FAR))]
    state = _state(body, *shops)
    state = replace(state, regions={"land": RegionState(id="land", name="Land", bounds=(22, 0, 60, 60), owner_faction_id=1)})  # the ground under the near shop is hostile now
    assert _chosen(state, body) == (expected, expected, expected)


def test_the_choice_changes_when_the_body_sees_the_place_under_another_holder() -> None:
    """A new sighting replaces the sign, and the choice goes with it."""
    body = _shops(HOSTILE)
    state = _state(body)
    assert _chosen(state, body) == ("building:21",) * 3
    seen = replace(_known(20, "shop", NEAR, PlaceSign(serves=("BUY", "SELL"), work_offered=True)), last_seen_tick=NOW)
    body = with_known_places(body, [seen], 8)
    assert _chosen(state, body) == ("building:20",) * 3


# ── the search's first step ──────────────────────────────────────────────────

TOWN = RegionState(id="town", name="town", bounds=(0, 0, 90, 90), kind="TOWN")
HERE, THERE, BEYOND = (10.0, 10.0), (20.0, 10.0), (40.0, 10.0)


def _first_place(body: Any, sign: PlaceSign, *refusals: PlaceRefusal) -> tuple:
    """The search's first step for a body that knows the place under test at THERE and a sign with no services farther on."""
    body = with_known_places(body, [_known(20, "shop", THERE, sign, *refusals), _known(21, "smithy", BEYOND)], 8)
    state = replace(_state(body), regions={TOWN.id: TOWN})
    return _nearest_known_settlement_place(state, body, HERE)


def _at_home(**kw: Any) -> Any:
    return _human(pos=HERE, **kw)


SELLS, EATS, HIRES = PlaceSign(serves=("SELL",)), PlaceSign(serves=("EAT",)), PlaceSign(serves=("REPAIR",), work_offered=True)


@pytest.mark.parametrize("body,sign,expected", [
    (_at_home(gold=0, goods=3), SELLS, THERE),
    (_at_home(gold=0), SELLS, BEYOND),                          # nothing to spare
    (_at_home(gold=5, goods=3), SELLS, THERE),                  # it can pay for a meal: one look at the town through any place there
    (_at_home(gold=5), SELLS, THERE),                           # with or without goods to sell
    (_at_home(gold=5), PlaceSign(serves=("REST",)), THERE),
    (_at_home(gold=5), EATS, THERE),
    (_at_home(gold=0), EATS, BEYOND),                           # no coin for a meal
    (_at_home(gold=0), HIRES, THERE),
    (_at_home(gold=0, sleep_debt=99.0), HIRES, BEYOND),         # it could not finish a shift
    (_at_home(gold=0), PlaceSign(serves=("REST",)), BEYOND),    # nothing there helps a hungry body
    (_at_home(gold=0), PlaceSign(), THERE),                     # no services seen: it stays
    (_at_home(gold=0), PlaceSign(work_offered=True, open=False), THERE),
])
def test_a_place_whose_shown_services_cannot_help_is_no_first_step(body: Any, sign: PlaceSign, expected: tuple) -> None:
    """By what the sign shows and what the body is now."""
    assert _first_place(body, sign) == expected


@pytest.mark.parametrize("refusal,expected", [
    (PlaceRefusal(SELL, NOW - 1), BEYOND),
    (PlaceRefusal(WORK, NOW - 1), BEYOND),
    (PlaceRefusal(MEAL, NOW - 1), BEYOND),
    (PlaceRefusal(RefusalPurpose.TRADE_OR_WORK, NOW - 1), BEYOND),
    (PlaceRefusal(BED, NOW - 1), THERE),
    (PlaceRefusal(SELL, NOW - 100_000), THERE),
])
def test_a_place_that_refused_the_body_is_no_first_step(refusal: PlaceRefusal, expected: tuple) -> None:
    """Refused to sell, work or a meal inside the recheck time; the services it shows would help, and a sign with none changes nothing."""
    assert perception_settings().place_recheck_ticks < 100_000
    body = _at_home(gold=0, goods=3)  # broke: a sale helps only a body that lacks the price of a meal
    assert _first_place(body, SELLS, refusal) == expected
    assert _first_place(body, PlaceSign(), refusal) == expected
