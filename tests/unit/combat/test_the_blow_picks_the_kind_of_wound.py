"""A blow from the smallest share on leaves one wound, of the kind its damage tags and share pick (TCK-20270102-WOUNDS-HEAL-IN-KINDS)."""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, EquipSlot
from src.engine.combat import CombatResolutionSystem

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

A, V = 1, 2


def _attacker(weapon):
    slots = {} if weapon is None else {EquipSlot.MAIN_HAND: weapon}
    return (V2EntityBuilder(A).kind("hero").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD, learned_skills={"power_strike", "fireball"})
            .combat(hp=500, max_hp=500, atk=30, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=50.0)
            .equipment(slots=slots, durability={slot: 100.0 for slot in slots}).build())


def _defender(max_hp):
    return (V2EntityBuilder(V).kind("goblin").location(11.0, 10.0).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=max_hp, max_hp=max_hp, atk=1, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).build())


def _state(attacker, defender):
    return AuthoritativeState(tick=5, seed=42, entities={A: attacker, V: defender})


def _plain(attacker, defender):
    return CombatResolutionSystem.resolve_attack(attacker, defender, _state(attacker, defender))


def _skill(skill_id):
    def blow(attacker, defender):
        return CombatResolutionSystem.resolve_skill_usage(attacker, defender, _state(attacker, defender), skill_atk=40.0, skill_id=skill_id)
    return blow


def _area(attacker, defender):
    return CombatResolutionSystem.resolve_aoe_attack(attacker, defender.navigation.position, 1, _state(attacker, defender), defender=defender)[V]


def _wound_at_a_third(weapon, blow):
    """The wound of ``blow`` on a body it takes about a third of full health from."""
    attacker = _attacker(weapon)
    damage = blow(attacker, _defender(10000)).damage_taken
    update = blow(attacker, _defender(int(damage / 0.35)))
    return update.wound_update.wounds_add[0]


@pytest.mark.parametrize("weapon, blow, kind", [
    ("iron_sword", _plain, "cut"),
    ("wooden_staff", _plain, "bruise"),
    (None, _plain, "bruise"),  # the fists row
    ("iron_sword", _skill("power_strike"), "cut"),  # a physical skill takes the tags of the normal attack
    (None, _skill("power_strike"), "bruise"),
    (None, _skill("fireball"), "cut"),  # a magical skill: the default row
    ("wooden_staff", _area, "cut"),  # an area blow: the default row
])
def test_the_kind_of_the_wound_follows_the_blow(weapon, blow, kind):
    wound = _wound_at_a_third(weapon, blow)
    assert wound.kind == kind
    assert 0.25 <= wound.severity < 0.5


def _inflicted(damage, tags=("physical", "blunt")):
    update = CombatResolutionSystem._get_wound_infliction(_attacker(None), _defender(100), damage, 5, tags)
    return None if update is None else update.wounds_add[0]


def test_a_quarter_of_full_health_wounds_and_a_fifth_does_not():
    assert _inflicted(25).kind == "bruise"
    assert _inflicted(20) is None
    assert _inflicted(24) is None


def test_the_numbers_are_the_rows_times_the_share():
    wound = _inflicted(35)
    assert (wound.severity, wound.atk_penalty, wound.def_penalty, wound.max_hp_penalty, wound.speed_penalty) == (0.35, 1.05, 0.7, 3, 0.0)


def test_half_of_full_health_leaves_a_deep_wound():
    assert _inflicted(50).kind == "deep_wound"
