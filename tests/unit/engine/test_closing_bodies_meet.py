"""Two bodies that close on each other meet (TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET, COMB-012).

The real kernel with default flags and held pursuits. Each control switches the two rules of ``src/engine/closing_step.py`` off, which is the movement
ladder as it was: the same bodies then dance two tiles apart and no blow lands."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, TaskComponent
from src.engine import movement
from src.engine.closing_step import REROUTE_WAIT_COUNT
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

MAX_HP = 300
TICKS = 12


def _fighter(eid, pos, faction):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (
        V2EntityBuilder(eid)
        .kind("hero" if role == EntityRole.HERO else "monster")
        .location(*pos)
        .identity(role=role, faction=faction)
        .combat(hp=MAX_HP, max_hp=MAX_HP, atk=60, def_stat=30, attack_range=1, readiness=100.0, alive=True)
        .lifecycle(active=True)
        .build()
    )


def _holding(entity, point, target_id, mode, reason=None):
    """A held move in the shape the tactical pass writes it."""
    navigation = replace(entity.navigation, target=point, movement_mode=mode, target_purpose=purpose_of(entity, None, mode), target_gated=True)
    payload = {"target_position": point, "target_id": target_id, "stale_ticks": 1, "recent_positions": [entity.navigation.position],
               "target_identity_source": "legacy_fallback"}
    if reason:
        payload["reason"] = reason
    return replace(entity, navigation=navigation, task=TaskComponent(work_kind="ENTITY_MOVE", payload=payload))


def _pursuing(entity, target):
    return _holding(entity, target.navigation.position, target.id, MovementMode.PURSUE)


def _run(bodies, ticks=TICKS):
    """Tick the real kernel; return the bodies after each tick."""
    kernel = Kernel(
        profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=AuthoritativeState(tick=1, seed=42, entities={b.id: b for b in bodies}),
        rng=DeterministicRNG(42), flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(),
        governor=PinnedNormalGovernor(),
    )
    seen = []
    try:
        for _ in range(ticks):
            kernel.tick_once()
            seen.append(dict(kernel._state.entities))
    finally:
        kernel.shutdown()
    return seen


def _rules_off(monkeypatch):
    monkeypatch.setattr(movement, "came_into_reach", lambda *args: False)
    monkeypatch.setattr(movement, "waits_for_claim", lambda *args: False)


def _pair(first_pos, second_pos):
    """Ids 1 and 2, hostile, each holding a pursuit of the other."""
    one, two = _fighter(1, first_pos, Faction.HERO_GUILD), _fighter(2, second_pos, Faction.MONSTER_HORDE)
    return [_pursuing(one, two), _pursuing(two, one)]


def _three():
    """The recorded shape (frontier_living_world s123, bodies 5, 13, 14): a lower-id ally of one side steps onto the tile between the pair."""
    ally, near, far = _fighter(1, (11.0, 9.0), Faction.HERO_GUILD), _fighter(2, (10.0, 10.0), Faction.HERO_GUILD), _fighter(3, (12.0, 10.0), Faction.MONSTER_HORDE)
    return [_pursuing(ally, far), _pursuing(near, far), _pursuing(far, near)]


def _hurt(seen):
    return {eid for eid, body in seen[-1].items() if body.combat.hp < MAX_HP}


PAIRS = {
    "row": ((10.0, 10.0), (12.0, 10.0)),
    "row, ids swapped": ((12.0, 10.0), (10.0, 10.0)),
    "column": ((10.0, 10.0), (10.0, 12.0)),
    "column, ids swapped": ((10.0, 12.0), (10.0, 10.0)),
    "diagonal": ((10.0, 10.0), (11.0, 11.0)),
    "other diagonal": ((10.0, 10.0), (9.0, 11.0)),
}


@pytest.mark.parametrize("geometry", PAIRS)
def test_two_closing_bodies_meet_and_a_blow_lands(geometry):
    seen = _run(_pair(*PAIRS[geometry]))

    assert _hurt(seen), "no blow landed"


@pytest.mark.parametrize("geometry", PAIRS)
def test_control_without_the_rules_the_pair_never_meets(monkeypatch, geometry):
    _rules_off(monkeypatch)

    seen = _run(_pair(*PAIRS[geometry]))

    assert not _hurt(seen)


def test_a_body_whose_quarry_came_into_reach_holds_as_an_arrival_and_its_pursuit_ends_next_tick():
    seen = _run(_pair(*PAIRS["diagonal"]), ticks=2)

    held = seen[0][2]
    assert held.navigation.position == (11.0, 11.0)
    assert (held.navigation.wait_count, held.navigation.oscillation_count, held.navigation.last_failure_reason) == (0, 0, None)
    assert seen[1][2].task.work_kind != "ENTITY_MOVE" or seen[1][2].task.payload.get("action") is not None


def test_three_bodies_the_claimed_middle_tile_is_waited_out_and_a_blow_lands():
    seen = _run(_three())

    assert _hurt(seen), "no blow landed"
    assert max(body.navigation.wait_count for tick in seen for body in tick.values()) <= REROUTE_WAIT_COUNT


def test_control_three_bodies_without_the_rules_no_blow_lands(monkeypatch):
    _rules_off(monkeypatch)

    assert not _hurt(_run(_three()))


def test_a_fleeing_body_whose_step_is_claimed_still_sidesteps():
    claimant = _holding(_fighter(1, (13.0, 9.0), Faction.HERO_GUILD), (13.0, 11.0), None, MovementMode.REPOSITION)
    threat = _fighter(3, (13.0, 11.0), Faction.MONSTER_HORDE)  # beside the claimed tile (13, 10): a closing body would wait here
    fleeing = _holding(_fighter(2, (12.0, 10.0), Faction.HERO_GUILD), (16.0, 10.0), 3, MovementMode.RETREAT, reason="FLEE_THREAT")

    seen = _run([claimant, fleeing, threat], ticks=1)

    assert seen[0][1].navigation.position == (13.0, 10.0), "the setup lost its claim"
    assert seen[0][2].navigation.position in ((12.0, 9.0), (12.0, 11.0))


def test_a_pursuer_whose_quarry_moves_away_this_tick_still_steps():
    quarry = _fighter(1, (12.0, 10.0), Faction.MONSTER_HORDE)
    quarry = _holding(quarry, (18.0, 10.0), 2, MovementMode.RETREAT, reason="FLEE_THREAT")
    pursuer = _fighter(2, (10.0, 10.0), Faction.HERO_GUILD)

    seen = _run([quarry, _pursuing(pursuer, quarry)], ticks=1)

    assert seen[0][1].navigation.position == (13.0, 10.0), "the quarry did not move away"
    assert seen[0][2].navigation.position == (11.0, 10.0)


def test_two_runs_of_one_seed_are_equal():
    first, second = _run(_three()), _run(_three())

    assert [{i: b.to_canonical_dict() for i, b in t.items()} for t in first] == [{i: b.to_canonical_dict() for i, b in t.items()} for t in second]
