"""A held shift is woken by a present threat to life only (designer ruling 2026-10-29; Bible 04, Standing Needs Escalate).

The scored brain's own reading (``decision.danger_reading.read_danger``), asked of the held subject: a threat that is engaged with it or closing on it. A
threat that only stands near does not stop work. This is the threat event alone: what else wakes a body at work, a need come to press among it, is ``busy_wakes``
(``action_wake``)."""
from __future__ import annotations

from src.core.decision_bids import ThreatStanding
from src.core.state import AuthoritativeState, EntityState
from src.engine.decision.danger_reading import read_danger


def held_work_is_threatened(entity: EntityState, state: AuthoritativeState) -> bool:
    """True when a threat is engaged with the subject of a held shift or closing on it (the brain then re-decides; a stopped shift pays the part done)."""
    return any(t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING) for t in read_danger(entity, state).threats)
