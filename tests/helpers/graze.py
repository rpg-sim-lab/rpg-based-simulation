"""A body's chance to be only grazed, set by hand: 0.0 for a test about something else than the luck of a blow, 1.0 to graze it."""
from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.state import EntityState


def with_graze_chance(body: EntityState, chance: float = 0.0) -> EntityState:
    """``body`` with the stored chance ``chance``."""
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, evasion=chance))
