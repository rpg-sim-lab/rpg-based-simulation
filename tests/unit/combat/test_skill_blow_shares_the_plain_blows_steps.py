"""A plain blow and a skill blow share one resolution (TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT).

The table of plain blows was written from the code before the two copies were joined; a number in it is never changed to make a change pass."""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, EquipSlot
from src.engine.combat import CombatResolutionSystem
from src.engine.domain.combat_actions import CombatActions
from src.engine.domain.skill_actions import SkillActions
from tests.helpers.swing import landed

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

A, V = 1, 10


def _attacker(x=10.0):
    return (V2EntityBuilder(A).kind("hero").location(x, 10.0).identity(faction=Faction.HERO_GUILD, learned_skills={"power_strike"})
            .combat(hp=500, max_hp=500, atk=30, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=50.0)
            .equipment(slots={EquipSlot.MAIN_HAND: "iron_sword"}, durability={EquipSlot.MAIN_HAND: 100.0}).build())


def _defender(hp, x=11.0):
    return (V2EntityBuilder(V).kind("goblin").location(x, 10.0).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=hp, max_hp=hp, atk=1, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True)
            .equipment(slots={EquipSlot.TORSO: "leather_armor"}, durability={EquipSlot.TORSO: 100.0}).build())


def _state(*bodies):
    return AuthoritativeState(tick=5, seed=42, entities={b.id: b for b in bodies})


# name: (defender hp, outcome, alive, hp delta, grudge, defeats counted, wounds, transfers)
TABLE = {
    "hit": (1000, "SURVIVE", True, -21, 0.021, {}, 0, []),
    "wounding hit": (40, "SURVIVE", True, -21, 0.525, {}, 1, []),
    "kill": (20, "KILL", False, -21, 1.05, {A: 1}, 0, ["KILL_REWARD"]),
}


@pytest.mark.parametrize("name", sorted(TABLE))
def test_a_plain_blows_update_is_as_the_table_says(name):
    hp, outcome, alive, hp_delta, grudge, defeats, wounds, transfers = TABLE[name]
    attacker, defender = _attacker(), _defender(hp)
    state = _state(attacker, defender)
    ups = landed(CombatActions.execute_attack(attacker, {"action": "ATTACK", "target_id": V}, 5, [], state), state)
    mine, theirs = ups[A], ups[V]
    combat = theirs.combat
    assert (combat.outcome_kind, combat.alive_set, combat.hp_delta, combat.damage_taken, combat.is_lethal) == (outcome, alive, hp_delta, -hp_delta, True)
    assert (mine.readiness_delta, mine.stamina_update.current_delta, mine.equipment.durability_delta) == (-100.0, -5.0, {EquipSlot.MAIN_HAND: -1.0})
    assert [t.transfer_kind for t in mine.resource_transfers] == transfers
    assert (mine.quest, theirs.equipment, theirs.group_id_set, theirs.strategic) == (None, None, None, None)  # no hunt held; a plain blow wears no armour
    assert theirs.social.grudge_delta == {A: pytest.approx(grudge)}
    assert [(b.target_id, b.sentiment_delta, b.familiarity_delta) for b in theirs.social.bond_updates] == [(A, -0.1, 0.05)]
    assert theirs.social.combat_loss_delta == defeats
    assert (0 if theirs.wound_update is None else len(theirs.wound_update.wounds_add)) == wounds
    assert [(b.attacker_id, b.defender_id, b.damage) for b in combat.fight_blows] == [(A, V, -hp_delta)]


def test_a_refused_plain_blow_is_as_before():
    attacker, defender = _attacker(), _defender(1000, x=16.0)
    ups = CombatActions.execute_attack(attacker, {"action": "ATTACK", "target_id": V}, 5, [], _state(attacker, defender))
    assert list(ups) == [A]
    assert (ups[A].readiness_delta, ups[A].navigation.failure_reason.value, ups[A].stamina_update) == (-50.0, "OUT_OF_RANGE", None)


@pytest.mark.parametrize("hp, defeats", [(20, {A: 1}), (1000, {})])
def test_a_skill_blow_counts_a_defeat_only_when_it_kills(hp, defeats):
    attacker, defender = _attacker(), _defender(hp)
    state = _state(attacker, defender)
    ups = landed(SkillActions.execute_skill(attacker, {"action": "SKILL", "skill_id": "power_strike", "target_id": V}, 5, [], state), state)
    social = ups[V].social
    assert social is not None
    assert social.combat_loss_delta == defeats
    assert list(social.grudge_delta) == [A]


def test_a_refused_skill_still_costs_ten_readiness():
    attacker, defender = _attacker(), _defender(1000, x=16.0)
    ups = SkillActions.execute_skill(attacker, {"action": "SKILL", "skill_id": "power_strike", "target_id": V}, 5, [], _state(attacker, defender))
    assert list(ups) == [A]
    assert ups[A].readiness_delta == -10.0


def test_two_blows_on_one_body_each_keep_their_skill_after_the_merge():
    attacker, defender = _attacker(), _defender(1000)
    state = _state(attacker, defender)
    plain = CombatResolutionSystem.resolve_attack(attacker, defender, state)
    skilled = CombatResolutionSystem.resolve_skill_usage(attacker, defender, state, 45.0, skill_id="power_strike")
    assert [b.skill_id for b in plain.merge(skilled).fight_blows] == [None, "power_strike"]
