"""A held shift is woken by a present threat to life only (designer ruling 2026-10-29; Bible 04, Standing Needs Escalate).

The tactical pass's own tests, asked of the held subject: the living neighbours it perceives as hostile (``tactical.perceived_threats``) that make a present
threat (``decision.threat_reading.read_threats``). Hunger is not asked: a shift is only taken if it finishes before the starvation line."""
from __future__ import annotations

from src.core.state import AuthoritativeState, EntityState
from src.engine.decision.threat_reading import read_threats
from src.engine.perceived_neighbours import perceived_neighbours
from src.engine.tactical_threat import perceived_threats


def held_work_is_threatened(entity: EntityState, state: AuthoritativeState) -> bool:
    """True when a perceived hostile makes a present threat to the subject of a held shift (the brain then re-decides; the wage is forfeited)."""
    neighbors = perceived_neighbours(entity, state, 10.0)  # as the tactical pass
    hostiles = perceived_threats(entity, neighbors)
    return read_threats(entity, hostiles, state).is_present
