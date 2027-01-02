"""The price of land on a goal (Bible ch04): the health the way and the stay would take, as a share of the health left, on the recover bid's scale."""
from __future__ import annotations

import pytest

from src.content.recover_settings import recover_settings
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import GoalKind
from src.engine.land_cost import goal_land_rows, land_cost
from src.engine.walking_clock import own_pace

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("unit")]

UNPRICED = {GoalKind.COMBAT_RETREAT.value, GoalKind.SOCIAL.value, GoalKind.LEAVE_LAND.value}
ARRIVAL = {GoalKind.OWN_LAND.value, GoalKind.GUILD_JOIN.value, GoalKind.OCCUPATION_CHANGE.value, GoalKind.CURIOSITY.value}


def _body(kind: str = "human", at: float = 5.0, hp: int = 100) -> EntityState:
    return V2EntityBuilder(7).kind(kind).location(at, 5.0).combat(hp=hp, max_hp=100).build()


def _region(region_id: str, x0: int, x1: int, level: float = 2.0) -> RegionState:
    return RegionState(id=region_id, name=region_id, bounds=(x0, 0, x1, 10), hazard_level=level, hazard_kind="NATURAL_TERRAIN")


def _state(body: EntityState, *regions: RegionState) -> AuthoritativeState:
    return AuthoritativeState(tick=0, seed=1, entities={body.id: body}, regions={r.id: r for r in regions})


def _price(body: EntityState, regions: list[RegionState], x: float, stay: int) -> float:
    return land_cost(body, _state(body, *regions), (x, 5.0), stay)


def test_every_goal_kind_has_a_row_and_a_missing_one_stops_the_run() -> None:
    """A new goal can never be unpriced by accident."""
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    rows = goal_land_rows(catalog)

    assert set(rows) == {kind.value for kind in GoalKind}
    assert {kind for kind, row in rows.items() if not row.priced} == UNPRICED
    assert {kind for kind, row in rows.items() if row.priced and row.stay_ticks == 0} == ARRIVAL
    assert rows[GoalKind.HUNGER.value].stay_ticks == 10
    del catalog.hazard_settings["hazard_settings"].goals[GoalKind.GUILD.value]
    with pytest.raises(ValueError, match="guild"):
        goal_land_rows(catalog)


def test_a_human_pays_for_the_stay_by_the_health_it_has_left() -> None:
    """Level 2 land takes 100 health in 600 ticks at a share of 1, so a human (share 0.5) loses 25 in 300 ticks."""
    weight = recover_settings().health_weight
    land = [_region("bad", 0, 40)]

    assert _price(_body(), land, 5.0, 300) == pytest.approx(weight * 0.25)
    assert _price(_body(hp=50), land, 5.0, 300) == pytest.approx(weight * 0.5)
    assert _price(_body(hp=10), land, 5.0, 300) == pytest.approx(weight)


def test_the_way_is_paid_at_the_bodys_own_pace() -> None:
    """Six tiles at this body's ticks a tile, 100/1200 health a tick at level 2 and a share of one half."""
    weight = recover_settings().health_weight
    body = _body()

    assert _price(body, [_region("bad", 0, 40)], 11.0, 0) == pytest.approx(weight * 6 * own_pace(body) * (100 / 1200) / 100)


def test_a_kind_at_home_on_the_land_pays_nothing_and_so_does_harmless_land() -> None:
    """The rate is the drain's own."""
    assert _price(_body("goblin"), [_region("bad", 0, 40)], 11.0, 300) == 0.0
    assert _price(_body(), [_region("good", 0, 40, level=0.0)], 11.0, 300) == 0.0


def test_a_goal_without_a_place_pays_nothing() -> None:
    """Never the own tile plus a stay."""
    body = _body()

    assert land_cost(body, _state(body, _region("bad", 0, 40)), None, 300) == 0.0


def test_land_the_body_does_not_see_is_not_priced_and_the_target_is() -> None:
    """Harmful land from 20 to 30 tiles is beyond the 10 tiles the body sees: crossing it costs nothing, a target on it costs the stay."""
    body = _body()
    land = [_region("far", 25, 35)]

    assert _price(body, land, 60.0, 300) == 0.0
    assert _price(body, land, 30.0, 300) == pytest.approx(recover_settings().health_weight * 0.25)
