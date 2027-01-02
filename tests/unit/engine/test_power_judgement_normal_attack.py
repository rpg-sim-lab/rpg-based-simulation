"""The estimate of strength reads the normal attack a body really has (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC)."""
from __future__ import annotations

import pytest

from src.content.blow_settings import normal_attack_of
from src.core.builder import V2EntityBuilder
from src.core.skills import SkillCategory
from src.core.state import CombatComponent, EquipmentComponent, EquipSlot, ReadOnlyDict
from src.engine.blow_numbers import attack_of, defence_against
from src.engine.power_judgement import fighting_power


def _body(eid: int, archetype: str | None = None, weapon: str | None = None):
    builder = V2EntityBuilder(eid).replace_combat(CombatComponent(hp=100, max_hp=100, atk=10, def_stat=6))
    if archetype:
        builder.identity(properties={"archetype_id": archetype})
    if weapon:
        builder.replace_equipment(EquipmentComponent(
            slots=ReadOnlyDict({EquipSlot.MAIN_HAND: weapon}), durability=ReadOnlyDict({EquipSlot.MAIN_HAND: 100.0})))
    return builder.build()


def test_a_druid_with_a_staff_judges_itself_by_its_thorn_shot_not_its_arm():
    druid, farmer = _body(1, "forest_druid", "wooden_staff"), _body(2, weapon="wooden_staff")
    row = normal_attack_of(druid)
    assert row.id == "thorn_shot"

    gain = attack_of(druid, SkillCategory.MAGICAL) * row.strength / row.pace - farmer.combat.atk

    assert fighting_power(druid) - fighting_power(farmer) == pytest.approx(gain)
    assert gain > 0


def test_the_defence_counted_is_the_one_against_what_the_foe_strikes_with():
    farmer, brute, druid = _body(1), _body(2), _body(3, "forest_druid", "wooden_staff")

    assert fighting_power(farmer, brute) == fighting_power(farmer)  # a physical foe: the stored defence
    assert fighting_power(farmer, druid) - fighting_power(farmer) == (
        defence_against(farmer, SkillCategory.MAGICAL) - farmer.combat.def_stat) * 0.5
