"""A body that closes on another and finds the way blocked steps round toward it, not away from it (COMB-012).

The chaser stands on one row with its quarry, and a body of its own side stands between them, beside the quarry. The tile beside the quarry that is off the row is free.
Both the quarry and the body between are stunned for the whole run, so only the chaser moves. The chaser starts already pursuing (setup state before tick 0), and the real kernel with default
flags does the rest. The town is far off behind the chaser, so a walk home leads away from the quarry and cannot carry the chaser out of the loop by chance. A second test keeps the sidestep's caution toward every other hostile, for the wolf: with a second
hostile beside the free tile next to the quarry, it takes the other tile.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional, Tuple

import pytest

from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, EntityState, StatusEffectState
from src.engine.legality import LegalityServiceV2
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

# The chaser is beside the quarry after three steps and needs one decision to strike. A chaser that steps back and forth is still doing so long after this.
TICKS = 30
CHASER, BETWEEN, QUARRY, SECOND_HOSTILE = 1, 2, 3, 4
QUARRY_AT, BETWEEN_AT, CHASER_AT = (19.0, 0.0), (20.0, 0.0), (21.0, 0.0)
BLOCKED_AT, BESIDE_QUARRY, AWAY, SECOND_AT = (20.0, 1.0), (19.0, 1.0), (21.0, 1.0), (19.0, 2.0)
FAR_TOWN = (81.0, 0.0)


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, hp: int, atk: int, def_stat: int, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _stunned(body: EntityState) -> EntityState:
    effect = StatusEffectState(kind="stunned", source="scenario", expires_tick=1000)
    return replace(body, combat=replace(body.combat, status_effects=(effect,)))


@dataclass(frozen=True)
class _Kind:
    chaser: EntityState
    between: EntityState
    quarry: EntityState


def _guard(body_id: int, pos: Tuple[float, float]) -> EntityState:
    return _body(body_id, pos, "human", "town_council", "frontier_guard", hp=300, atk=60, def_stat=15)


def _orc(body_id: int, pos: Tuple[float, float]) -> EntityState:
    return _body(body_id, pos, "orc", "orc_clan", "orc_brute", hp=150, atk=18, def_stat=5)


def _wolf(body_id: int, pos: Tuple[float, float], hunger: float = 0.0) -> EntityState:
    return _body(body_id, pos, "wolf", "wild_beast_pack", "hungry_wolf", hp=300, atk=60, def_stat=15, hunger=hunger)


def _worker(body_id: int, pos: Tuple[float, float]) -> EntityState:
    return _body(body_id, pos, "human", "town_council", "village_worker", hp=100, atk=10, def_stat=0)


KINDS = {
    "a_guard_after_an_orc": _Kind(_guard(CHASER, CHASER_AT), _worker(BETWEEN, BETWEEN_AT), _orc(QUARRY, QUARRY_AT)),
    "a_wolf_after_a_person": _Kind(_wolf(CHASER, CHASER_AT, hunger=85.0), _wolf(BETWEEN, BETWEEN_AT), _worker(QUARRY, QUARRY_AT)),
}


def _pursuing(chaser: EntityState, at: Tuple[float, float]) -> EntityState:
    """``chaser`` on ``at``, holding the pursuit step of the tactical pass toward the quarry."""
    navigation = replace(chaser.navigation, position=at, target=QUARRY_AT, movement_mode=MovementMode.PURSUE)
    task = replace(chaser.task, work_kind="ENTITY_MOVE", payload={"target_position": QUARRY_AT, "target_id": QUARRY})
    return replace(chaser, navigation=navigation, task=task)


def _world(kind: _Kind, chaser_at: Tuple[float, float], second: Optional[EntityState] = None) -> AuthoritativeState:
    bodies = [_pursuing(kind.chaser, chaser_at), _stunned(kind.between), _stunned(kind.quarry)]
    if second is not None:
        bodies.append(_stunned(second))
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=FAR_TOWN)


def _hostiles_at(state: AuthoritativeState, pos: Tuple[float, float]) -> list:
    return LegalityServiceV2.get_engaged_hostiles_at_pos(pos, state.entities[CHASER], state)


def _chaser_at(state: AuthoritativeState) -> Tuple[float, float]:
    return state.entities[CHASER].navigation.position


def _struck(state: AuthoritativeState) -> bool:
    return state.entities[QUARRY].combat.last_attacker_id == CHASER


@pytest.mark.parametrize("kind", KINDS.values(), ids=KINDS)
def test_a_chaser_blocked_by_a_body_beside_its_quarry_reaches_and_strikes_it(kind):
    state = _world(kind, CHASER_AT)
    assert state.town_center == FAR_TOWN and state.entities[BETWEEN].navigation.position == BETWEEN_AT
    assert _hostiles_at(state, CHASER_AT) == [], "the body between is no enemy of the chaser"
    assert _hostiles_at(state, BESIDE_QUARRY) == [QUARRY], "the quarry is an enemy, and the free tile beside it touches it alone"

    run = run_scenario(state, ticks=TICKS, observe=_chaser_at, trace=_chaser_at, until=_struck)

    assert run.first_tick is not None, f"no strike in {TICKS} ticks, the chaser stood at {run.trace}"
    assert run.final_state.entities[QUARRY].navigation.position == QUARRY_AT


@pytest.mark.parametrize("kind", [KINDS["a_wolf_after_a_person"]], ids=["a_wolf_after_a_person"])
def test_a_second_hostile_beside_the_free_tile_is_still_stepped_round(kind):
    """The first step from (20, 1), where the way toward the quarry is the body between. The control lacks only the second hostile.

    No guard row: with two enemies equally near, the guard turns on the other one, a decision and not a sidestep."""
    second = replace(kind.quarry, id=SECOND_HOSTILE, navigation=replace(kind.quarry.navigation, position=SECOND_AT))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert _chaser_at(state) == BLOCKED_AT and _hostiles_at(state, BLOCKED_AT) == [] and _hostiles_at(state, AWAY) == []
        assert _hostiles_at(state, BESIDE_QUARRY) == ([QUARRY, SECOND_HOSTILE] if arm == "treatment" else [QUARRY])
        return True

    result = run_with_control(lambda: _world(kind, BLOCKED_AT), ticks=TICKS, observe=_chaser_at, check_setup=check_setup,
                              until=lambda s: _chaser_at(s) != BLOCKED_AT,
                              stage_treatment=lambda s: replace(s, entities={**s.entities, SECOND_HOSTILE: _stunned(second)}))

    assert result.treatment.observed == AWAY, "the other hostile is kept away from"
    assert result.control.observed == BESIDE_QUARRY, "with the quarry alone there, the chaser steps beside it"
