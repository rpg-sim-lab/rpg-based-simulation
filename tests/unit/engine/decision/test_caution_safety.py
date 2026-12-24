"""The safety trait the scored brain reads: the average of the need and the drive profile (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.world.motivation.pressure_resolver import MotivationPressureResolver


@pytest.mark.parametrize("need, drive, expected", [("high", "low", 0.6), ("high", None, 0.9), (None, "low", 0.3), (None, None, 0.0)],
                         ids=["both_average", "need_only", "drive_only", "neither"])
def test_caution_safety_averages_what_the_profiles_declare(need, drive, expected):
    catalog = SimpleNamespace(
        get_need_profile=lambda _: SimpleNamespace(needs={"safety": need} if need else {}),
        get_drive_profile=lambda _: SimpleNamespace(drives={"safety": drive} if drive else {}),
    )
    entity = SimpleNamespace(identity=SimpleNamespace(properties={"need_profile_id": "n", "drive_profile_id": "d"}))
    assert MotivationPressureResolver(catalog).caution_safety(entity) == pytest.approx(expected)
