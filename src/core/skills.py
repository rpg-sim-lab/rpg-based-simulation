"""The words of a skill the code knows. The skills themselves are rows of data/content/progression/skills.yaml, read by ``src.content.skills``."""
from __future__ import annotations

from enum import Enum


class SkillEffect(Enum):
    """What a skill does (``effect`` of its row)."""
    BLOW = "blow"
    EVASION = "evasion"


class SkillCategory(Enum):
    """``category`` of a skill's row."""
    PHYSICAL = "physical"
    MAGICAL = "magical"
    ELEMENTAL = "elemental"
