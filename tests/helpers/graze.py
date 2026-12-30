"""A body's chance to be only grazed, set by hand: 0.0 for a test about something else than the luck of a blow, 1.0 to graze it."""
from __future__ import annotations

import dataclasses
from typing import Any


def with_graze_chance(body: Any, chance: float = 0.0) -> Any:
    """``body`` with the stored chance ``chance``."""
    return dataclasses.replace(body, combat=dataclasses.replace(body.combat, evasion=chance))
