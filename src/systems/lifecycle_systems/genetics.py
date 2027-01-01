"""
Skill Scaling System, and the old genetic profile record.

Covers:
- LEG-RPG-145: Skill Scaling (Types)
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict
from enum import Enum


class SkillType(str, Enum):
    """Skill scaling type."""
    PHYSICAL = "PHYSICAL"
    MAGICAL = "MAGICAL"
    ELEMENTAL = "ELEMENTAL"
    HYBRID = "HYBRID"


@dataclass(frozen=True, slots=True)
class GeneticProfile:
    """Read only when an old save that names this class by this path is loaded; the birth gift (src/core/birth_gift.py) took its place."""
    strength_mult: float = 1.0
    agility_mult: float = 1.0
    intelligence_mult: float = 1.0
    wisdom_mult: float = 1.0
    constitution_mult: float = 1.0
    charisma_mult: float = 1.0


@dataclass(frozen=True, slots=True)
class SkillDefinition:
    """Definition of a learnable skill."""
    id: str
    name: str
    skill_type: SkillType
    base_power: float = 10.0
    primary_attribute: str = "strength"  # Which attribute drives scaling
    secondary_attribute: str = ""  # Optional secondary scaling
    level_requirement: int = 1


class SkillScalingSystem:
    """
    Computes skill power based on skill type and attribute ownership.
    """

    @staticmethod
    def compute_skill_power(
        skill: SkillDefinition,
        effective_stats: Dict[str, float]
    ) -> float:
        """
        LEG-RPG-145: Physical/Magical/Elemental skills scale differently.

        Scaling formulas:
        - PHYSICAL: base * (1 + primary_stat/100)
        - MAGICAL: base * (1 + primary_stat/80 + secondary_stat/200)
        - ELEMENTAL: base * (1 + primary_stat/90) * 1.1 (element bonus)
        - HYBRID: base * (1 + (primary + secondary) / 150)
        """
        primary = effective_stats.get(skill.primary_attribute, 10.0)
        secondary = effective_stats.get(skill.secondary_attribute, 0.0) if skill.secondary_attribute else 0.0

        if skill.skill_type == SkillType.PHYSICAL:
            return skill.base_power * (1 + primary / 100)
        elif skill.skill_type == SkillType.MAGICAL:
            return skill.base_power * (1 + primary / 80 + secondary / 200)
        elif skill.skill_type == SkillType.ELEMENTAL:
            return skill.base_power * (1 + primary / 90) * 1.1
        elif skill.skill_type == SkillType.HYBRID:
            return skill.base_power * (1 + (primary + secondary) / 150)
        else:
            return skill.base_power
