"""A judgement context for a test that states only its clock: the engine reads night and the tick from the state, never from a caller."""
from __future__ import annotations

from typing import Mapping, Optional

from src.core.state import AuthoritativeState, EntityState

DAY_WORLD_TIME = 1000
NIGHT_WORLD_TIME = 0


def clock(night: bool = False, tick: Optional[int] = None, entities: Optional[Mapping[int, EntityState]] = None) -> AuthoritativeState:
    """A state at day or night and at ``tick`` (None: no tick, so no signal is dated and no hit is recent)."""
    return AuthoritativeState(tick=tick, seed=0, world_time=NIGHT_WORLD_TIME if night else DAY_WORLD_TIME, entities=dict(entities or {}))
