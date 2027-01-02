"""Real-kernel scenes: a body finds its way off wide harmful land, and searches calm ground first (Bible ch04, "Leaving Land That Harms").

The harm is wide: no harmless tile is within the reach of the rest tile search. A hungry wolf takes ground that does not harm it before harmful ground, and a fed wolf far inside bad land sets out, by one
seeded draw, and walks straight until it sees calm ground."""
from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import replace

import pytest

from src.content_semantics.land_hazard import hazard_rate
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine.rest_tile import tile_off_bad_land
from tests.helpers.scenario import run_scenario, run_with_control
from tests.mechanic_scenarios.test_a_body_leaves_land_that_harms_it import _body

pytestmark = [pytest.mark.domain("environment"), pytest.mark.level("mechanic_scenario"), pytest.mark.slow]

WOLF = 1
CALM_FROM_X = 28
HUNGRY_AT, FED_AT = (20.0, 30.0), (100.0, 100.0)


@pytest.fixture(autouse=True)
def _quiet_logs() -> Iterator[None]:
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _wolf(at: tuple, hunger: float) -> EntityState:
    body = _body(WOLF, at, "wolf", hunger=hunger)
    return replace(body, combat=replace(body.combat, hp=16, max_hp=16))


def _state(at: tuple, hunger: float, regions: list) -> AuthoritativeState:
    return AuthoritativeState(tick=1, seed=1, entities={WOLF: _wolf(at, hunger)}, regions={r.id: r for r in regions}, next_entity_id=2, next_node_id=1000)


def _region(region_id: str, bounds: tuple, level: float = 0.0) -> RegionState:
    return RegionState(id=region_id, name=region_id, bounds=bounds, hazard_level=level, hazard_kind="ARCANE_CORRUPTION" if level else None)


def _thicket_and_meadow(level: float) -> list:
    return [_region("thicket", (0, 0, CALM_FROM_X - 1, 59), level), _region("meadow", (CALM_FROM_X, 0, 60, 59))]


def _ring_of_meadows() -> list:
    """One bad square with calm land on all four sides, 40 tiles from its middle."""
    return [_region("thicket", (60, 60, 140, 140), 2.0), _region("west", (0, 0, 59, 200)), _region("east", (141, 0, 200, 200)),
            _region("north", (60, 0, 140, 59)), _region("south", (60, 141, 140, 200))]


def _row(state: AuthoritativeState) -> tuple:
    body = state.entities[WOLF]
    x, y = body.navigation.position
    return (int(x), int(y)), body.combat.alive


def _on_harm(state: AuthoritativeState, tile: tuple) -> bool:
    for region in state.regions.values():
        x0, y0, x1, y1 = region.bounds
        if x0 <= tile[0] <= x1 and y0 <= tile[1] <= y1:
            return hazard_rate(region, state.entities[WOLF]) > 0.0
    return False


def test_a_hungry_wolf_searches_the_calm_land_first_and_lives() -> None:
    """Control: the same two regions where neither harms."""
    def setup(state: AuthoritativeState, arm: str) -> bool:
        return _on_harm(state, HUNGRY_AT) is (arm == "treatment")

    run = run_with_control(lambda: _state(HUNGRY_AT, 58.0, _thicket_and_meadow(0.0)), ticks=600, observe=_row, trace=_row, check_setup=setup,
                           stage_treatment=lambda s: replace(s, regions={r.id: r for r in _thicket_and_meadow(5.0)}))

    way = [tile for tile, _ in run.treatment.trace]
    assert run.treatment.observed[1], f"it died at {way[-1]} after {len(way)} ticks"
    out = next((n for n, tile in enumerate(way) if tile[0] >= CALM_FROM_X), None)
    assert out is not None and out < 60, (out, way[:60:5])
    assert sum(1 for tile in way if tile[0] < CALM_FROM_X) < len(way) // 4, way[::20]
    assert sum(1 for tile, _ in run.control.trace if tile[0] < CALM_FROM_X) > len(way) // 4, "harmless ground there is searched as before"


def test_a_blocked_way_out_turns_to_a_side_and_keeps_it() -> None:
    """Control: the same walk with nothing in the way keeps its tile."""
    run = run_scenario(_state(FED_AT, 0.0, _ring_of_meadows()), ticks=30, observe=_row)
    walking = run.final_state
    body = walking.entities[WOLF]
    held = tile_off_bad_land(walking, body)
    assert held is not None and body.navigation.position != FED_AT, "the walk is under way"
    assert tile_off_bad_land(replace(walking, tick=walking.tick + 50), body) == held, "a later ask draws nothing new"
    dx, dy = held[0] - body.navigation.position[0], held[1] - body.navigation.position[1]
    assert dx == 0 or dy == 0, "one straight way"
    walled = replace(walking, terrain={**walking.terrain, (int(held[0]), int(held[1])): "WALL"})

    turned = tile_off_bad_land(walled, body)

    assert turned is not None and turned != held
    turn_x, turn_y = turned[0] - body.navigation.position[0], turned[1] - body.navigation.position[1]
    assert (turn_x == 0) != (dx == 0) and (turn_y == 0) != (dy == 0), (held, turned)
    assert tile_off_bad_land(walled, body) == turned, "the same question, the same answer"


def test_a_fed_wolf_forty_tiles_inside_bad_land_walks_straight_out() -> None:
    """Control: the start itself is harmful ground."""
    assert _on_harm(_state(FED_AT, 0.0, _ring_of_meadows()), (int(FED_AT[0]), int(FED_AT[1])))
    run = run_scenario(_state(FED_AT, 0.0, _ring_of_meadows()), ticks=400, observe=_row, trace=_row)

    way = [tile for tile, _ in run.trace]
    assert run.observed[1], f"it died at {way[-1]}"
    out = next((n for n, tile in enumerate(way) if not _on_harm(run.final_state, tile)), None)
    assert out is not None, way[::20]
    moved = {(x - int(FED_AT[0]), y - int(FED_AT[1])) for x, y in way[:30]}
    assert len(moved) > 5, moved
    assert all(dx == 0 and dy >= 0 for dx, dy in moved) or all(dx == 0 and dy <= 0 for dx, dy in moved) \
        or all(dy == 0 and dx >= 0 for dx, dy in moved) or all(dy == 0 and dx <= 0 for dx, dy in moved), moved
