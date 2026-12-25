"""Every kill site pays kill_xp and records the landed blow (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES).

The KILL_REWARD transfer's XP is kill_xp(killer, victim): level and power band, never a role (an `ACTOR` kind has no band, so only the level ratio counts here),
and it carries its terms. Each landed blow (damage > 0) is one FightBlow on the defender's CombatUpdate; a multi-attack gives one per attacker with its share.
No kill creates coin, an area kill included (owner #1093 8025134361, item 3).
"""
from __future__ import annotations

from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState
from src.engine.combat import CombatResolutionSystem
from src.progression.combat_xp import kill_xp


def _actor(eid, faction=Faction.HERO_GUILD, role=EntityRole.HERO, hp=100, level=1, pos=(0, 0)):
    return (V2EntityBuilder(eid).kind("ACTOR").location(*pos).identity(faction=faction).identity(role=role)
            .combat(hp=hp, max_hp=hp, atk=100, readiness=100.0).identity(evolution_level=level).build())


def _monster(eid=2, hp=10, level=5, pos=(0, 0)):
    return _actor(eid, faction=Faction.MONSTER_HORDE, role=EntityRole.MONSTER, hp=hp, level=level, pos=pos)


def _kill_rewards(update):
    return [t for t in update.resource_transfers if t.transfer_kind == "KILL_REWARD" and t.xp_reward > 0]


def test_resolve_attack_pays_kill_xp_and_records_the_blow():
    hero, monster = _actor(1), _monster()
    state = AuthoritativeState(tick=7, seed=1, entities={1: hero, 2: monster})
    upd = CombatResolutionSystem.resolve_attack(hero, monster, state)
    (reward,) = _kill_rewards(upd)
    assert reward.xp_reward == kill_xp(hero, monster).amount == 24          # 8 x min(5/1, 3.0) x 1 (no band)
    assert reward.xp_grant.kind == "KILL" and reward.xp_grant.amount == reward.xp_reward
    (blow,) = upd.fight_blows
    assert (blow.attacker_id, blow.defender_id, blow.damage, blow.tick) == (1, 2, upd.damage_taken, 7)
    assert (blow.attacker_level, blow.defender_level, blow.attacker_band, blow.defender_band) == (1, 5, None, None)


def test_kill_xp_does_not_read_the_victim_s_role():
    # AC 4: no role gate on kill XP (a shopkeeper pays as a monster of the same level would).
    hero, keeper = _actor(1), _actor(2, faction=Faction.MONSTER_HORDE, role=EntityRole.SHOPKEEPER, hp=10, level=2)
    state = AuthoritativeState(tick=1, seed=1, entities={1: hero, 2: keeper})
    upd = CombatResolutionSystem.resolve_attack(hero, keeper, state)
    assert [t.xp_reward for t in _kill_rewards(upd)] == [16]   # 8 x 2/1


def test_a_hit_that_does_not_kill_records_the_blow_and_pays_nothing():
    hero, monster = _actor(1), _monster(hp=1000)
    upd = CombatResolutionSystem.resolve_attack(hero, monster, AuthoritativeState(tick=3, seed=1, entities={1: hero, 2: monster}))
    assert not _kill_rewards(upd) and len(upd.fight_blows) == 1 and upd.fight_blows[0].damage > 0


def test_resolve_skill_usage_pays_kill_xp():
    hero, monster = _actor(1), _monster(level=2)
    upd = CombatResolutionSystem.resolve_skill_usage(hero, monster, AuthoritativeState(tick=1, seed=1, entities={1: hero, 2: monster}), skill_atk=500)
    assert [t.xp_reward for t in _kill_rewards(upd)] == [16] and upd.fight_blows[0].damage == CombatResolutionSystem.calculate_damage(hero, monster, base_atk=500)   # 8 x 2/1
    assert upd.outcome_kind == "KILL"


def test_a_skill_hit_that_does_not_kill_is_survived_and_pays_nothing():
    hero, monster = _actor(1), _monster(hp=1000)
    upd = CombatResolutionSystem.resolve_skill_usage(hero, monster, AuthoritativeState(tick=1, seed=1, entities={1: hero, 2: monster}), skill_atk=50)
    assert upd.outcome_kind == "SURVIVE" and not _kill_rewards(upd)


def test_a_multi_attack_kill_pays_the_first_attacker_and_records_one_blow_per_attacker():
    a, b, monster = _actor(1, level=1), _actor(3, level=5), _monster(level=5)
    state = AuthoritativeState(tick=4, seed=1, entities={1: a, 3: b, 2: monster})
    upd = CombatResolutionSystem.resolve_multi_attack([a, b], monster, state)
    (reward,) = _kill_rewards(upd)
    assert reward.xp_reward == kill_xp(a, monster).amount == 24             # 8 x min(5/1, 3.0); read from the FIRST attacker, who receives it (movement.py lift)
    assert [(bl.attacker_id, bl.damage) for bl in upd.fight_blows] == [(i.attacker_id, i.damage) for i in upd.simultaneous_intents]


def test_an_aoe_kill_pays_kill_xp_and_no_coin():
    caster, monster, splashed = _actor(1), _monster(hp=1, level=2, pos=(1, 0)), _monster(eid=3, hp=1, level=3, pos=(2, 0))
    state = AuthoritativeState(tick=2, seed=1, entities={1: caster, 2: monster, 3: splashed})
    updates = CombatResolutionSystem.resolve_aoe_attack(caster, (1, 0), 1, state, defender=monster)
    transfers = updates[1].resource_transfers
    # one transfer per kill, main target then splash victim: XP only, and no empty KILL_REWARD beside it
    assert [(t.source_id, t.xp_reward, t.gold_delta) for t in transfers] == [
        (2, kill_xp(caster, monster).amount, 0), (3, kill_xp(caster, splashed).amount, 0)]
    assert updates[2].fight_blows and updates[2].fight_blows[0].attacker_id == 1
