"""
src/observability/xp_facts.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM

A body's XP of one tick: what its accepted transfers gave it (``EntityUpdate.xp_credits``) set against what its points and level actually changed by, so XP
that no credit explains is shown, never hidden. Pure and read-only.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from src.content.progression_settings import progression_settings
from src.core.state import EntityState
from src.core.update_models.resources import XpCredit
from src.progression.leveling import LevelingService

# The evolution phase's rested multiplier and level cap, mirrored for the accounting only (observability imports no engine module). Tests run the real phase against
# them, and a drift also shows as unexplained XP in the rows.
RESTED_XP_MULTIPLIER = 1.5
LEVEL_CAP = 100


def xp_gained(before: EntityState, after: EntityState) -> int:
    """The XP the state took in: the change in points plus what the levels passed consumed."""
    gained = after.identity.evolution_points - before.identity.evolution_points
    low, high = before.identity.evolution_level, after.identity.evolution_level
    if high != low:
        settings = progression_settings()
        gained += sum(LevelingService.get_xp_required(level, settings) for level in range(low, high))
    return gained


def _credit(credit: XpCredit) -> Dict[str, Any]:
    grant = credit.grant
    terms = () if grant is None else grant.terms
    return {"amount": credit.amount, "source_kind": credit.source_kind, "source": "other" if grant is None else grant.kind.lower(),
            "opponents": [{"eid": t.opponent_id, "level": t.opponent_level, "level_factor": t.level_factor, "band_factor": t.band_factor} for t in terms]}


def xp_row(tick: int, before: EntityState, after: EntityState, credits: Sequence[XpCredit]) -> Optional[Dict[str, Any]]:
    """The xp row's fields, or None when the body was given and gained nothing. ``tick`` is the tick of ``before``, the one the rested buff is read at.
    ``raw`` is the credits' sum, ``applied`` what the state took, and ``unexplained`` the difference from the raw sum (times the rested multiplier). At the level
    cap the XP past it is ``dropped_at_cap``, not unexplained."""
    gained = xp_gained(before, after)
    if not credits and not gained:
        return None
    raw = sum(c.amount for c in credits)
    rested = before.biological.well_rested_until >= tick
    expected = int(raw * (RESTED_XP_MULTIPLIER if rested else 1.0))
    dropped = max(0, expected - gained) if after.identity.evolution_level >= LEVEL_CAP else 0
    return {"raw": raw, "rested": rested, "applied": gained, "unexplained": gained + dropped - expected, "dropped_at_cap": dropped,
            "credits": [_credit(c) for c in credits]}
