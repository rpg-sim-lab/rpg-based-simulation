"""TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN.

The movement phase skipped a body by the TICK-START snapshot (`state.entities`), so a body the actions phase had already
killed this tick (its merged update takes hp to 0) still took its queued step. The opportunity attack of that step killed
it a second time and the killer was paid a second KILL_REWARD. The phase now reads the body's merged update too: a body
dead this tick takes no move and is not attacked again. A living body with the same move still steps and pays its
opportunity attack (negative control). Turn order and the other phases are not changed.
"""
from __future__ import annotations

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.killed_this_tick import killed_this_tick
from src.engine.pipeline_phases.movement import MovementPhase

GOBLIN, ORC = 1, 2


def _goblin():
    return (V2EntityBuilder(GOBLIN).kind("goblin").location(10.0, 10.0)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0, attack_range=1)
            .lifecycle(active=True).identity(faction=Faction.MONSTER_HORDE).build())


def _fleeing_orc(hp):
    return (V2EntityBuilder(ORC).kind("orc").location(10.0, 11.0)
            .combat(hp=hp, max_hp=100, alive=True, readiness=100.0)
            .lifecycle(active=True).identity(faction=Faction.HERO_GUILD)
            .navigation(target=(10.0, 20.0), movement_mode=MovementMode.RETREAT)
            .task(work_kind="ENTITY_MOVE", payload={"target_position": (10.0, 20.0), "reason": "PANIC_RETREAT"}).build())


def _route(orc_hp, merged_hit):
    state = AuthoritativeState(tick=1, seed=42, entities={GOBLIN: _goblin(), ORC: _fleeing_orc(orc_hp)})
    upd = StateUpdate(entity_updates={ORC: EntityUpdate(entity_id=ORC, combat=CombatUpdate(hp_delta=-merged_hit))}) if merged_hit else StateUpdate()
    return MovementPhase.route_movement_intent(state, upd)


def test_a_body_killed_earlier_this_tick_takes_no_move_and_is_not_attacked_again():
    refined = _route(orc_hp=1, merged_hit=1)  # the actions phase took its last hp
    orc = refined.entity_updates.get(ORC)
    assert orc is None or orc.new_position is None, "a body killed this tick must not step"
    assert (orc.combat.hp_delta if orc and orc.combat else 0) == -1, "no second hit on top of the kill"
    goblin = refined.entity_updates.get(GOBLIN)
    assert goblin is None or not goblin.resource_transfers, "the killer is not paid a second kill reward by this phase"


def test_a_living_body_with_the_same_move_still_steps_and_pays_its_opportunity_attack():
    refined = _route(orc_hp=100, merged_hit=0)
    orc = refined.entity_updates.get(ORC)
    assert orc is not None and orc.new_position is not None, "a living fleeing body still steps"
    assert orc.combat is not None and orc.combat.hp_delta < 0, "and still pays the opportunity attack"


def test_a_mover_whose_update_has_no_combat_part_skips_the_apply_and_still_steps(monkeypatch):
    """The skip path: an update with no combat or lifecycle part cannot change liveness, so the apply is never called."""
    from src.engine.apply import ApplyPath

    calls = []
    real = ApplyPath._apply_entity_update
    monkeypatch.setattr(ApplyPath, "_apply_entity_update", staticmethod(lambda e, u: calls.append(1) or real(e, u)))
    state = AuthoritativeState(tick=1, seed=42, entities={GOBLIN: _goblin(), ORC: _fleeing_orc(100)})
    upd = StateUpdate(entity_updates={ORC: EntityUpdate(entity_id=ORC, new_position=None)})
    refined = MovementPhase.route_movement_intent(state, upd)
    assert refined.entity_updates[ORC].new_position is not None, "the mover still steps"
    assert not calls, "no apply for an update that cannot change liveness"


def test_killed_this_tick_guard():
    orc = _fleeing_orc(5)
    assert killed_this_tick(orc, None) is False
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC)) is False
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC, combat=CombatUpdate(hp_delta=-4))) is False
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC, combat=CombatUpdate(hp_delta=-5))) is True
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC, combat=CombatUpdate(hp_delta=-50))) is True
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC, combat=CombatUpdate(alive_set=False))) is True
    assert killed_this_tick(orc, EntityUpdate(entity_id=ORC, combat=CombatUpdate(hp_delta=-9, alive_set=True))) is True  # no claim outranks the losses
