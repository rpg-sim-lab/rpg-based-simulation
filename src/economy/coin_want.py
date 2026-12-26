"""How much a body wants coin: the share of its reserve it is short of, scaled by its wealth drive."""
from __future__ import annotations


def coin_wanted(purse: float, reserve: float, wealth_drive: float) -> float:
    """0 with the reserve in the purse; at an empty purse 0.5 for a body with no wealth drive and 1.0 for the strongest. ``reserve`` is the caller's (meals now, a price later)."""
    if reserve <= 0.0:
        return 0.0
    shortfall = max(0.0, min(1.0, (reserve - purse) / reserve))
    return shortfall * (0.5 + 0.5 * wealth_drive)
