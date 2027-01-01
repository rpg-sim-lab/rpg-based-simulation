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
from src.core.updates import EntityUpdate
from src.engine import movement
from src.engine.closing_step import REROUTE_WAIT_COUNT, Quarry, quarry_of, waits_for_claim
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

MAX_HP = 300
TICKS = 12
LANDING_TICKS = TICKS + 5  # a swing is half of these bodies' 11 ticks between blows, 6: it lands 5 ticks after the tick it starts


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


HERO_FIRST, MONSTER_FIRST = (Faction.HERO_GUILD, Faction.MONSTER_HORDE), (Faction.MONSTER_HORDE, Faction.HERO_GUILD)


def _pair(first_pos, second_pos, factions=HERO_FIRST):
    """Ids 1 and 2, hostile, each holding a pursuit of the other."""
    one, two = _fighter(1, first_pos, factions[0]), _fighter(2, second_pos, factions[1])
    return [_pursuing(one, two), _pursuing(two, one)]


def _three():
    """The recorded shape (frontier_living_world s123, bodies 5, 13, 14): a lower-id ally of one side steps onto the tile between the pair."""
    ally, near, far = _fighter(1, (11.0, 9.0), Faction.HERO_GUILD), _fighter(2, (10.0, 10.0), Faction.HERO_GUILD), _fighter(3, (12.0, 10.0), Faction.MONSTER_HORDE)
    return [_pursuing(ally, far), _pursuing(near, far), _pursuing(far, near)]


def _apart(bodies):
    (x1, y1), (x2, y2) = bodies[1].navigation.position, bodies[2].navigation.position
    return abs(x1 - x2) + abs(y1 - y2)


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
    seen = _run(_pair(*PAIRS[geometry]), ticks=LANDING_TICKS)

    assert _hurt(seen), "no blow landed"


@pytest.mark.parametrize("geometry", PAIRS)
def test_control_without_the_rules_the_pair_never_meets(monkeypatch, geometry):
    _rules_off(monkeypatch)

    seen = _run(_pair(*PAIRS[geometry]))

    assert not _hurt(seen)
    assert all(_apart(tick) >= 2 for tick in seen), "the control pair became adjacent"
    assert len({tick[1].navigation.position for tick in seen}) > 1, "the control pair never walked"


@pytest.mark.parametrize("factions", [HERO_FIRST, MONSTER_FIRST], ids=["the_monster_holds", "the_hero_holds"])
def test_a_body_whose_quarry_came_into_reach_holds_as_an_arrival_and_its_pursuit_ends_next_tick(factions):
    seen = _run(_pair(*PAIRS["diagonal"], factions), ticks=2)

    assert seen[0][1].navigation.position == (10.0, 11.0), "the quarry did not come"
    held = seen[0][2]
    assert held.navigation.position == (11.0, 11.0)
    assert (held.navigation.wait_count, held.navigation.oscillation_count, held.navigation.last_failure_reason) == (0, 0, None)
    assert seen[1][2].task.work_kind == "ENTITY_ACT"


@pytest.mark.parametrize("factions", [HERO_FIRST, MONSTER_FIRST], ids=["the_monster_holds", "the_hero_holds"])
def test_control_without_the_rules_the_body_whose_quarry_came_into_reach_does_not_hold(monkeypatch, factions):
    _rules_off(monkeypatch)

    seen = _run(_pair(*PAIRS["diagonal"], factions), ticks=1)

    assert seen[0][1].navigation.position == (10.0, 11.0), "the quarry did not come"
    held = seen[0][2].navigation
    assert (held.position, held.wait_count, held.last_failure_reason) != ((11.0, 11.0), 0, None)


def test_three_bodies_the_claimed_middle_tile_is_waited_out_and_a_blow_lands():
    seen = _run(_three(), ticks=LANDING_TICKS)

    assert [seen[0][i].navigation.wait_count for i in (2, 3)] == [1, 1], "the pair did not wait out the claim"
    assert _hurt(seen), "no blow landed"
    assert max(body.navigation.wait_count for tick in seen for body in tick.values()) <= REROUTE_WAIT_COUNT


def test_control_three_bodies_without_the_rules_no_blow_lands(monkeypatch):
    _rules_off(monkeypatch)

    assert not _hurt(_run(_three(), ticks=LANDING_TICKS))


def test_control_three_bodies_without_the_claim_wait_alone_the_pair_sidesteps(monkeypatch):
    monkeypatch.setattr(movement, "waits_for_claim", lambda *args: False)

    seen = _run(_three(), ticks=1)

    assert seen[0][2].navigation.position != (10.0, 10.0)
    assert seen[0][3].navigation.position != (12.0, 10.0)


def test_a_wounded_waiter_does_not_displace_a_body_onto_whose_tile_the_claim_was_made():
    """A swap or an earlier phase can claim a tile that was occupied at tick start: a waiter must not reach the yield rung with it."""
    waiter = _pursuing(_fighter(2, (10.0, 10.0), Faction.HERO_GUILD), _fighter(3, (12.0, 10.0), Faction.MONSTER_HORDE))
    waiter = replace(waiter, combat=replace(waiter.combat, hp=10))
    leaving = _fighter(4, (11.0, 10.0), Faction.HERO_GUILD)
    state = AuthoritativeState(tick=1, seed=42, entities={2: waiter, 4: leaving})
    object.__setattr__(state, "transient_claims", {(11, 10)})

    result = movement.MovementSystem.resolve_move(state, waiter, (11.0, 10.0), mode=MovementMode.PURSUE,
                                                  sliding=movement.SlidingTick(quarry=Quarry((12, 10), False)))

    assert 4 not in result
    assert result[2].new_position is None and result[2].navigation.wait_count_delta == 1


def test_the_claim_wait_ends_at_the_reroute_wait_count():
    body = _fighter(2, (10.0, 10.0), Faction.HERO_GUILD)
    state = AuthoritativeState(tick=1, seed=42, entities={2: body})
    object.__setattr__(state, "transient_claims", {(11, 10)})
    waited = replace(body, navigation=replace(body.navigation, wait_count=REROUTE_WAIT_COUNT))

    assert waits_for_claim(body, (11.0, 10.0), Quarry((12, 10), False), state)
    assert not waits_for_claim(waited, (11.0, 10.0), Quarry((12, 10), False), state)


@pytest.mark.parametrize(("mode", "reason", "closing"), [
    (MovementMode.PURSUE, None, True), (MovementMode.INTERCEPT, None, True), (MovementMode.REPOSITION, "BRACKETING", True),
    (MovementMode.REPOSITION, None, False), (MovementMode.RETREAT, "KITING", False), (MovementMode.RETREAT, "FLEE_THREAT", False),
])
def test_only_a_closing_move_on_a_living_body_has_a_quarry(mode, reason, closing):
    target = _fighter(3, (12.0, 10.0), Faction.MONSTER_HORDE)
    body = _holding(_fighter(2, (10.0, 10.0), Faction.HERO_GUILD), (12.0, 10.0), 3, mode, reason)
    entities = {2: body, 3: target}
    updates = {3: EntityUpdate(entity_id=3, new_position=(11.0, 10.0))}

    assert quarry_of(body, mode, entities, updates) == (Quarry((11, 10), True, body_id=3) if closing else None)
    assert quarry_of(body, mode, entities, updates, dead={3}) is None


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


# The quarry (id 1, moving first) steps from (11, 11) into reach of the hunter (id 2), but its own held move does not close on the hunter.
NOT_COMING_TO_MEET = {
    "passing by": (None, MovementMode.REGROUP, None),
    "closing on a third body": (3, MovementMode.PURSUE, None),
    "fleeing from the hunter": (2, MovementMode.RETREAT, "FLEE_THREAT"),
}


@pytest.mark.parametrize("case", NOT_COMING_TO_MEET)
def test_a_quarry_that_is_not_coming_to_meet_is_stepped_after_as_without_the_rules(monkeypatch, case):
    target_id, mode, reason = NOT_COMING_TO_MEET[case]

    def bodies():
        quarry = _holding(_fighter(1, (11.0, 11.0), Faction.MONSTER_HORDE), (6.0, 11.0), target_id, mode, reason)
        third = _fighter(3, (6.0, 11.0), Faction.HERO_GUILD)
        return [quarry, _pursuing(_fighter(2, (10.0, 10.0), Faction.HERO_GUILD), quarry), third]

    with_rules = _run(bodies(), ticks=1)[0]
    _rules_off(monkeypatch)
    without = _run(bodies(), ticks=1)[0]

    assert with_rules[1].navigation.position == (10.0, 11.0), "the quarry did not come into reach"
    assert with_rules[2].navigation.position != (10.0, 10.0), "the hunter stood"
    assert with_rules[2].navigation.position == without[2].navigation.position
