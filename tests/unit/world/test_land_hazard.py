"""The land's drain tick by tick (Bible ch05, "Hazard Impacts"), against numbers worked out by hand from 1200 ticks per level 1.0: `hazard_rate` is the one rate the drain reads."""
from dataclasses import replace

import pytest

from src.content_semantics.land_hazard import hazard_rate
from src.core.builder import V2EntityBuilder
from src.core.state import RegionState
from src.world.environment import EnvironmentService

LAND = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=1.0, hazard_kind="NATURAL_TERRAIN")

CASES = {
    # kind, land, the ticks a point is taken on: the undead name no natural land (the whole damage), the wolf takes none of it.
    "harmed": ("undead", {}, [3, 14, 24, 35]),
    "enduring": ("wolf", {}, []),
    "calamity": ("undead", {"calamity_intensity": 0.5}, [0, 7, 14, 21, 28, 35]),
    "calamity_and_miasma": ("undead", {"calamity_intensity": 0.5, "active_modifiers": ["MIASMA"]}, [2, 7, 11, 16, 21, 26, 30, 35]),
}


@pytest.mark.parametrize("case", CASES)
def test_the_drain_takes_one_point_on_exactly_these_ticks(case: str) -> None:
    """The same ticks for the same body and land, and no tick at all for a body that endures it."""
    kind, land, ticks_hit = CASES[case]
    body = V2EntityBuilder(7).kind(kind).location(5.0, 5.0).combat(hp=113, max_hp=113).build()
    region = replace(LAND, **land)

    drain = [EnvironmentService.calculate_hazard_drain(region, body, tick) for tick in range(40)]

    assert drain == [1 if tick in ticks_hit else 0 for tick in range(40)]
    assert (hazard_rate(region, body) > 0.0) is bool(ticks_hit)
