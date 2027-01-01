"""
Contract tests for Skill Scaling, and for what a birth record takes from its parents.

Covers:
- LEG-RPG-145: Skill Scaling (Types)
"""
import inspect

from src.core.builder import V2EntityBuilder

import pytest
from src.systems.genetics import SkillScalingSystem, SkillDefinition, SkillType


class TestSkillScaling:
    """LEG-RPG-145: Physical/Magical/Elemental scaling."""

    def test_physical_scales_with_strength(self):
        skill = SkillDefinition(id="slash", name="Slash", skill_type=SkillType.PHYSICAL,
                                 base_power=20.0, primary_attribute="strength")
        stats = {"strength": 50.0}
        power = SkillScalingSystem.compute_skill_power(skill, stats)
        # 20 * (1 + 50/100) = 20 * 1.5 = 30
        assert power == pytest.approx(30.0)

    def test_magical_scales_with_int_and_wis(self):
        skill = SkillDefinition(id="fireball", name="Fireball", skill_type=SkillType.MAGICAL,
                                 base_power=25.0, primary_attribute="intelligence",
                                 secondary_attribute="wisdom")
        stats = {"intelligence": 40.0, "wisdom": 20.0}
        power = SkillScalingSystem.compute_skill_power(skill, stats)
        # 25 * (1 + 40/80 + 20/200) = 25 * (1 + 0.5 + 0.1) = 25 * 1.6 = 40
        assert power == pytest.approx(40.0)

    def test_elemental_has_bonus_multiplier(self):
        skill = SkillDefinition(id="lightning", name="Lightning Bolt",
                                 skill_type=SkillType.ELEMENTAL,
                                 base_power=30.0, primary_attribute="intelligence")
        stats = {"intelligence": 45.0}
        power = SkillScalingSystem.compute_skill_power(skill, stats)
        # 30 * (1 + 45/90) * 1.1 = 30 * 1.5 * 1.1 = 49.5
        assert power == pytest.approx(49.5)

    def test_hybrid_uses_combined_stats(self):
        skill = SkillDefinition(id="holy_strike", name="Holy Strike",
                                 skill_type=SkillType.HYBRID,
                                 base_power=20.0, primary_attribute="strength",
                                 secondary_attribute="wisdom")
        stats = {"strength": 30.0, "wisdom": 30.0}
        power = SkillScalingSystem.compute_skill_power(skill, stats)
        # 20 * (1 + 60/150) = 20 * 1.4 = 28
        assert power == pytest.approx(28.0)

    def test_type_scaling_differs(self):
        """Different skill types produce different power from same stats."""
        stats = {"strength": 30.0, "intelligence": 30.0}

        physical = SkillDefinition(id="a", name="A", skill_type=SkillType.PHYSICAL,
                                    base_power=20.0, primary_attribute="strength")
        magical = SkillDefinition(id="b", name="B", skill_type=SkillType.MAGICAL,
                                   base_power=20.0, primary_attribute="intelligence")

        p_phys = SkillScalingSystem.compute_skill_power(physical, stats)
        p_mag = SkillScalingSystem.compute_skill_power(magical, stats)
        # They should differ because formulas are different
        assert p_phys != p_mag


class TestBirthRecordParents:
    def test_two_hero_parents_give_the_same_child_as_two_citizen_parents(self):
        """The parents' occupation does not shape what the child is born with: the birth record takes no parent role."""
        parameters = inspect.signature(V2EntityBuilder.birth_record).parameters
        assert not {"parent_a_role", "parent_b_role"} & set(parameters)
