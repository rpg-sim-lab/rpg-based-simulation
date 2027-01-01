"""A hit is judged on the health the tick's losses leave, not on a heal of the same tick, in the actions pass and in the movement pass (Bible ch01, Death Attribution).

If a pass judged the healed body, the hit would read as survived while the apply step ends the body all the same: a kill with no record and no reward."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.core.update_models.body import TaskUpdate
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.killed_this_tick import applied_this_tick, killed_this_tick
from tests.helpers.swing import one_tick_swings
from tests.unit.movement.test_mid_tick_hits_and_the_step import attack, body, generation

VICTIM, HITTER = 1, 9
HEAL = CombatUpdate(max_hp_delta=10, hp_delta=10)


@pytest.fixture(autouse=True)
def _short_swings():
    """The heal and the hit have to fall in one tick."""
    with one_tick_swings():
        yield


def _spends_a_vitality_point_then_is_hit(hp: int) -> AuthoritativeState:
    """The real pipeline: the victim (lower id) spends its point first in the actions pass, then the goblin beside it strikes for 4."""
    victim = body(VICTIM, (10.0, 11.0), Faction.HERO_GUILD, hp)
    victim = replace(victim, identity=replace(victim.identity, unspent_ap=1))
    state = AuthoritativeState(tick=10, seed=42, entities={VICTIM: victim, HITTER: body(HITTER, (10.0, 10.0), Faction.MONSTER_HORDE, 100)})
    spend = EntityUpdate(VICTIM, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ALLOCATE_AP", "attribute": "vitality", "amount": 1}))
    _, after = generation(state, StateUpdate(entity_updates={VICTIM: spend, HITTER: attack(HITTER, VICTIM)}))
    return after


def test_actions_pass_records_and_pays_the_kill_of_a_body_that_healed_first() -> None:
    after = _spends_a_vitality_point_then_is_hit(hp=3)
    victim = after.entities[VICTIM]
    assert (victim.combat.hp, victim.combat.alive, victim.lifecycle.active) == (0, False, False)
    record = victim.lifecycle.death_record
    assert record is not None and (record.cause.value, record.last_attacker_id) == ("COMBAT", HITTER)
    assert after.entities[HITTER].identity.evolution_points > 0, "the kill is paid"


def test_control_a_body_the_hit_leaves_alive_gets_the_heal() -> None:
    victim = _spends_a_vitality_point_then_is_hit(hp=30).entities[VICTIM]
    assert victim.combat.alive and victim.lifecycle.death_record is None
    assert victim.combat.hp > 30, "the point's heal is larger than the hit"


def test_movement_pass_reads_the_health_the_losses_leave() -> None:
    """A mover hit this tick is judged alive or dead on this body."""
    mover = body(VICTIM, (10.0, 11.0), Faction.HERO_GUILD, 5)
    hit = CombatUpdate(damage_taken=2, hp_delta=-2, attacker_id=HITTER, alive_set=True)
    assert applied_this_tick(mover, EntityUpdate(VICTIM, combat=hit.merge(HEAL))).combat.hp == 3
    fatal = CombatUpdate(damage_taken=5, hp_delta=-5, attacker_id=HITTER, alive_set=False)
    assert killed_this_tick(mover, EntityUpdate(VICTIM, combat=fatal.merge(HEAL)))
