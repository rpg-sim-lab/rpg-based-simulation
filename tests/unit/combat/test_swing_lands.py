"""A swing under way lands (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING): only the target's death or a building saves the target, and only the striker's death or
collapse breaks the swing off."""
from __future__ import annotations

import dataclasses

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.state import EntityState, StatusEffectState
from src.core.updates import StateUpdate
from src.engine.domain.combat_actions import CombatActions
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

STRIKER, TARGET, THIRD = 1, 2, 3
TICK = 7


def _person(entity_id: int = TARGET, pos: tuple = (1.0, 0.0)) -> EntityState:
    return make_entity(entity_id, kind="human", pos=pos, atk=5, attack_range=1, hp=500, max_hp=500, readiness=100.0,
                       properties={"faction_id": "town_council", "archetype_id": "village_worker"})


def _animal(kind: str, faction: str) -> EntityState:
    return make_entity(STRIKER, kind=kind, pos=(0.0, 0.0), atk=20, attack_range=1, hp=200, max_hp=200, readiness=100.0,
                       properties={"faction_id": faction})


def _part(body: EntityState, part: str, **changes: object) -> EntityState:
    return dataclasses.replace(body, **{part: dataclasses.replace(getattr(body, part), **changes)})


def _hit_by(body: EntityState, attacker_id: int, tick: int) -> EntityState:
    return _part(body, "combat", last_hit_tick=tick, last_hit_attackers=(attacker_id,))


def _mid_swing(striker: EntityState, target: EntityState) -> EntityState:
    state = make_state(entities=[striker, target], tick=TICK, world_time=1200)
    started = CombatActions.execute_attack(striker, {"target_id": target.id}, TICK, None, state)[striker.id]
    return dataclasses.replace(striker, action=started.action.set_record)


def _landing(*bodies: EntityState) -> StateUpdate:
    state = make_state(entities=list(bodies), tick=bodies[0].action.until_tick, world_time=1200)
    return ActionRoutingPhase.route(state, StateUpdate())


def test_a_boar_hit_by_another_body_still_lands_the_swing_it_began() -> None:
    boar = _mid_swing(_hit_by(_animal("boar", "wild_fauna"), TARGET, TICK - 1), _person())
    update = _landing(_hit_by(boar, THIRD, TICK + 1), _person(), _person(THIRD, (0.0, 1.0)))
    assert update.entity_updates[TARGET].combat.damage_taken > 0


def test_prey_that_walks_out_of_sight_is_still_hit() -> None:
    record = ActionRecord("blow", ActionTarget(TargetSort.BODY, TARGET), since_tick=TICK, until_tick=TICK + 5)  # the swing under way, as its start left it
    wolf = dataclasses.replace(_animal("wolf", "wild_beast_pack"), action=record)
    assert _landing(wolf, _person(pos=(90.0, 0.0))).entity_updates[TARGET].combat.damage_taken > 0


@pytest.mark.parametrize("status", ["stunned", "frozen"])
def test_a_stun_or_freeze_does_not_break_off_a_swing(status: str) -> None:
    orc = make_entity(STRIKER, kind="orc", pos=(0.0, 0.0), atk=20, attack_range=1, hp=200, max_hp=200, readiness=100.0,
                      properties={"faction_id": "orc_clan", "archetype_id": "orc_brute"})
    held = _part(_mid_swing(orc, _person()), "combat", status_effects=(StatusEffectState(status),))
    between = make_state(entities=[held, _person()], tick=TICK + 1, world_time=1200)
    kept = BodyActionPhase.run(between, StateUpdate()).entity_updates.get(STRIKER)
    assert kept is None or kept.action is None or not kept.action.clear
    assert _landing(held, _person()).entity_updates[TARGET].combat.damage_taken > 0
