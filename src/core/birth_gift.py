"""The rank of talent a body is born with (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND). The rule: src/content_semantics/birth_talent.py."""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["BirthGift", "UnknownBirthRankError"]


@dataclass(frozen=True, slots=True)
class BirthGift:
    """``rank`` names one row of the progression settings' ``birth_talent.ranks``. A body without a gift reads as the first, lowest row."""
    rank: str


class UnknownBirthRankError(ValueError):
    """A restored body or pregnancy, or a campaign survivor's record, holds a birth gift whose rank the settings have no row for: refused, never read as the lowest rank. A ValueError, so the restore route answers 400."""
