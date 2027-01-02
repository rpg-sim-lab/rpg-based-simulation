"""What a body is born with: its rank of talent (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND) and its traits (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR).
The rule: src/content_semantics/birth_talent.py."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Tuple

__all__ = ["BirthGift", "UnknownBirthRankError", "UnknownBirthTraitError"]


@dataclass(frozen=True, slots=True)
class BirthGift:
    """``rank`` names one row of the progression settings' ``birth_talent.ranks``; a body without a gift reads as the first, lowest row.
    ``traits`` are ids of ``birth_traits`` rows, in the order of their draw numbers."""
    rank: str
    traits: Tuple[str, ...] = ()

    def to_canonical_dict(self) -> Dict[str, Any]:
        """The record as plain data for hashing and checkpoints; a new list each time, so no two canonical forms share one."""
        return {"rank": self.rank, "traits": list(self.traits)}


class UnknownBirthRankError(ValueError):
    """A restored body or pregnancy, or a campaign survivor's record, holds a birth gift whose rank the settings have no row for: refused, never read as the lowest rank. A ValueError, so the restore route answers 400."""


class UnknownBirthTraitError(ValueError):
    """The same for a trait the settings have no row for: refused, never dropped."""
