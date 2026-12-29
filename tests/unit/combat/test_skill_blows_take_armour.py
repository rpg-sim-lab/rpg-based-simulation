"""A skill blow is mitigated like a plain blow, a physical skill is power times attack, and a passive is never an attack
(TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE)."""
from dataclasses import replace

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.skills import active_skill, skill_row
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.skills import SkillEffect
from src.core.state import AuthoritativeState
from src.engine.combat import CombatResolutionSystem
from src.engine.rpg_depth import SkillScalingService


def _body(eid, faction=Faction.HERO_GUILD, atk=12, def_stat=0, pos=(0, 0), strength=5):
    body = (V2EntityBuilder(eid).kind("ACTOR").location(*pos).identity(faction=faction, role=EntityRole.HERO)
            .combat(hp=1000, max_hp=1000, atk=atk, def_stat=def_stat, readiness=100.0).build())
    return replace(body, attributes=replace(body.attributes, strength=strength))


def _foe(def_stat, eid=2, pos=(1, 0)):
    return _body(eid, faction=Faction.MONSTER_HORDE, def_stat=def_stat, pos=pos)


def _skill_damage(attacker, defender, skill_id):
    skill = skill_row(skill_id)
    skill_atk = SkillScalingService.calculate_skill_damage(skill.power, skill.category.name, attacker.attributes, base_atk=attacker.combat.atk)
    state = AuthoritativeState(tick=1, seed=1, entities={attacker.id: attacker, defender.id: defender})
    return CombatResolutionSystem.resolve_skill_usage(attacker, defender, state, skill_atk).damage_taken


def _plain_damage(attacker, defender):
    state = AuthoritativeState(tick=1, seed=1, entities={attacker.id: attacker, defender.id: defender})
    return CombatResolutionSystem.resolve_attack(attacker, defender, state).damage_taken


@pytest.mark.parametrize("atk, def_stat, expected", [(10, 0, 14), (10, 4, 9), (12, 0, 17), (12, 4, 12)])
def test_power_strike_is_150_percent_attack_then_armour(atk, def_stat, expected):
    assert _skill_damage(_body(1, atk=atk), _foe(def_stat), "power_strike") == expected


@pytest.mark.parametrize("def_stat", [0, 4, 9])
def test_at_power_one_a_skill_blow_equals_the_plain_blow(def_stat):
    attacker, defender = _body(1), _foe(def_stat)
    skill_atk = SkillScalingService.calculate_skill_damage(1.0, "PHYSICAL", attacker.attributes, base_atk=attacker.combat.atk)
    state = AuthoritativeState(tick=1, seed=1, entities={1: attacker, 2: defender})
    assert CombatResolutionSystem.resolve_skill_usage(attacker, defender, state, skill_atk).damage_taken == _plain_damage(attacker, defender)


@pytest.mark.parametrize("skill_id", ["power_strike", "HEAVY_STRIKE"])
def test_strength_is_not_added_again_to_a_physical_skill(skill_id):
    assert _skill_damage(_body(1, strength=5), _foe(4), skill_id) == _skill_damage(_body(1, strength=50), _foe(4), skill_id)


@pytest.mark.parametrize("skill_id", ["power_strike", "HEAVY_STRIKE", "fireball"])
def test_armour_reduces_every_skill_blow(skill_id):
    assert _skill_damage(_body(1), _foe(4), skill_id) < _skill_damage(_body(1), _foe(0), skill_id)


def test_a_splash_is_reduced_by_the_victims_defence():
    caster = _body(1, atk=18)

    def splashed(def_stat):
        primary, other = _foe(0, eid=2, pos=(1, 0)), _foe(def_stat, eid=3, pos=(2, 0))
        state = AuthoritativeState(tick=1, seed=1, entities={1: caster, 2: primary, 3: other})
        return CombatResolutionSystem.resolve_aoe_attack(caster, (1, 0), 1, state, defender=primary)[3].damage_taken

    assert splashed(0) == int(9 * 9 / 10) and splashed(5) == int(9 * 9 / 20)


def test_only_an_active_skill_can_be_struck_with():
    for skill_id in warmed_catalog().skills:
        skill = skill_row(skill_id)
        assert active_skill(skill_id) is (skill if skill.effect is SkillEffect.BLOW else None)
    assert active_skill("swift_reflexes") is None and active_skill("no_such_skill") is None
