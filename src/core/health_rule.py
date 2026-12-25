"""What a tick leaves of a body's health: its losses first, then its heals (Bible ch01, Death Attribution).

The apply step has the last word (`CombatPatch`, and the passive hunger step beside it). The phases that must name a death before it (the hit judging, the land, near-death
hardening) and the observers that explain one afterwards read the same functions, so none of them can count a heal the apply step will not."""
from __future__ import annotations

from typing import Any


def losses_of(combat: Any) -> int:
    """The health a CombatUpdate takes: its hits and the land, whatever heals it also carries. A net loss that names neither is still a loss, never a negative heal."""
    if combat is None:
        return 0
    return int(max(combat.damage_taken + combat.hazard_damage, -combat.hp_delta))


def settle_health(hp: int, combat: Any, max_hp: int) -> int:
    """The health left after the losses and then the heals of ``combat``. Losses that reach ``hp`` leave 0, and no heal of that tick counts."""
    if losses_of(combat) >= hp:
        return 0
    return min(max_hp, hp + combat.hp_delta)
