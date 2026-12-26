"""How much a body wants coin: the share of its reserve it is short of, scaled by its wealth drive."""
from __future__ import annotations

from src.content.coin_settings import coin_settings


def coin_wanted(purse: float, reserve: float, wealth_drive: float) -> float:
    """0 with the reserve in the purse; at an empty purse the base share for a body with no wealth drive, more with one (``coin_settings.yaml``). ``reserve`` is the caller's."""
    if reserve <= 0.0:
        return 0.0
    shortfall = max(0.0, min(1.0, (reserve - purse) / reserve))
    settings = coin_settings()
    return shortfall * (settings.coin_want_base + settings.coin_want_per_drive * wealth_drive)
