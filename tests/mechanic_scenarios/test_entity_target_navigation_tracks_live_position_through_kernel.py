"""A combat objective's navigation target tracks the target entity's LIVE position, through the real kernel
(TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES, AC1).

This is a regression guard, not a fix: on the current tree a combat objective is `defeat_enemy`, engagement is
the hostile branch, and the property already holds. Nothing else prevents it from regressing back to the
"point frozen at goal-win time" shape the ticket was filed for, and a unit test of the resolver cannot see
that, because the live path never calls the resolver for a combat objective.

World: a two-body arena built inside this module from two real compiled bodies of ``frontier_extended`` (seed 42), by ``replace(state, entities={12: first, 44: second})`` and nothing else removed or patched
(no species or faction is changed on a body): e12, a human of the merchant_league (hp 80), and e44, an undead of undead_remnants (hp 130), eight tiles apart on a clear row of plain tiles, (10, 10) and (18, 10), by day.
They are hostile by faction verdict, both PERCEIVE the other at t0 (asserted both ways, score 0.2268, a medium-visibility body at 8 tiles), and e12 is the WITHDRAWING side (the combat engagement posture toward e44 is
AVOID: CombatEngagementDecisionService.evaluate -> CombatPostureSelector.select), as the goblin of the original pair was. Both bodies move, so the target moves after the objective is created. Every need the brain reads is
set to zero at t0 so a need does not send either off the pursuit.

Why not the original pair: ``mechanic_scenario_combat_judgement_withdrawal`` (goblin_scout and orc_warchief) no longer works under PERC-02a (the shared world is unchanged). A goblin is a small body (visibility low) and a
still low-visibility body is never perceived short of touch (best score .132 < .2), so the second never perceived the goblin and never held a navigation target.

What is sampled: PURSUIT ticks (``_is_pursuit_tick``, the plain pursuit branch of the tactical pass), and in the human-chaser arena also INTERCEPTING ticks (``_is_intercept_tick``): since
TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS the quarry no longer pauses between flight legs, so the human reaches it by intercept steps and attacks without ever taking a plain pursuit step.
An intercept point lies ahead of the quarry by design (``PositioningService.find_intercept_position``, two tiles along the quarry's own heading), so those samples are held to that bound and not to MAX_LAG.
A retreat, avoid, wander, kite, bracket or cover target is a point the body navigates to, not the opponent's position, so it is counted in ``skipped`` (by reason) and not sampled.

Three arenas. MEETING is the pair above: both sides pursue, lag holds and they reach each other. It carries no count, because since
TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET two bodies that close on each other meet in 3 to 7 pursuit ticks a side (the older counts came from the
two dancing around each other). The two CHASE arenas carry the count, one per pursuer, a human and an undead: the other body stands four tiles away with 3 hp at t0, its own brain flees, and the
pursuer follows (measured over 60 ticks: the undead 29 plain-pursuit ticks, the human 29 intercept ticks and no plain one, attacking on 22; neither quarry dies). Nothing is forced per tick. ``N_FLOOR`` is the owner's number.

While both bodies move, the human chaser is held to its target: the quarry's tile as the tick began, or the intercept lead from it. Reaching and attacking are asserted only in the standing-quarry control
(the eastern body frozen at t0): all bodies move one tile a tick, so a fleeing quarry in the open is not caught. The plain-pursuit targets sampled stay within MAX_LAG of the opponent's live position, which is consistent with the documented single-axis diagonal pursuit limit
(docs/engine/known_limitations.md section 1.1), not with a frozen target point.
"""
from collections import Counter
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.calendar import is_night
from src.core.movement_modes import MovementMode
from src.core.region_resolution import is_inside_world
from src.core.state import StatusEffectState
from src.engine.appraisal import perceives
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.tile_distance import chebyshev_tile_distance
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories

WORLD_ID = "frontier_extended"
SEED = 42
TICKS = 60
FIRST, SECOND = 12, 44                   # compiled bodies of frontier_extended s42: a human of the merchant_league (hp80, the WITHDRAWING side: posture AVOID toward the undead) and an undead of undead_remnants (hp130, ENGAGE)
DISTANCE = 8  # MEETING: tiles apart in a row (Chebyshev = Manhattan); the owner-approved scenario distance (#715 6974976880)
CHASE_DISTANCE, FLEEING_HP = 4, 3  # CHASE: tiles apart, and the quarry's health at t0
N_FLOOR = 9  # pursuit ticks of a chasing body: the owner's number (#715 6974976880)
# Navigation steps one axis at a time, so a live target is allowed to lag the opponent by one step.
MAX_LAG = 2
INTERCEPT_LEAD = 2  # how far ahead of the quarry the code aims an intercept (positioning.py, find_intercept_position)
# An opponent this many tiles (Manhattan) from where it stood when a target was set has moved clearly.
CLEAR_MOVE = 2


def _arena(left=FIRST, distance=DISTANCE, right_hp=None, still=False):
    """The compiled frontier_extended with ONLY the two pair bodies left (``replace(state, entities={...})``), ``left`` at (10, 10) and the other ``distance`` tiles east on a clear row,
    needs zeroed, by day; ``right_hp`` sets the eastern body's health."""
    state = compile_world(WORLD_ID, SEED)
    right = SECOND if left == FIRST else FIRST
    first, second = state.entities[left], state.entities[right]
    left_at, right_at = (10.0, 10.0), (10.0 + distance, 10.0)
    assert first.navigation.lodged_in is None and second.navigation.lodged_in is None
    first = replace(first, navigation=replace(first.navigation, position=left_at, target=None, path=[], last_moved_tick=None))
    second = replace(second, navigation=replace(second.navigation, position=right_at, target=None, path=[], last_moved_tick=None))
    # Setup only, at t0 (nothing is forced per tick): both bodies start with every need the brain reads at zero, so a need does not send either one off the pursuit (hunger, sleep_debt, rest_pressure).
    first, second = (replace(e, biological=replace(e.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0)) for e in (first, second))
    if right_hp is not None:
        second = replace(second, combat=replace(second.combat, hp=right_hp))
    if still:  # setup only: the eastern body cannot step or strike (legality.py:207, :289)
        second = replace(second, combat=replace(second.combat, status_effects=[StatusEffectState(kind="frozen")]))
    state = empty_inventories(replace(state, entities={left: first, right: second}))  # the scenario is about the navigation target, not about what the two bodies carry
    # A compiled world starts at world_time 0, which is night. By night neither body perceives the other (PERC-02a), so neither would hold a target; the scenario runs by day (owner #715 6971973729).
    state = replace(state, world_time=DAY_WORLD_TIME)
    line = [(x, 10) for x in range(10, 10 + distance + 1)]  # the straight line between the two bodies, ends included
    building_tiles = {(int(b.position[0]), int(b.position[1])) for b in state.buildings.values()}
    for tile in line:
        assert is_inside_world(state, (float(tile[0]), float(tile[1]))), f"{tile} is outside the world"
        assert state.terrain.get(tile) not in (None, "WALL"), f"{tile} is not passable terrain: {state.terrain.get(tile)!r}"
        assert tile not in building_tiles, f"{tile} is inside a building"
    for e in state.entities.values():
        assert (int(e.navigation.position[0]), int(e.navigation.position[1])) in (line[0], line[-1]) and e.combat.alive, f"entity {e.id} is not at an end of the line, alive"
    assert set(state.entities) == {FIRST, SECOND}
    first, second = state.entities[left], state.entities[right]
    night = is_night(state.world_time)
    assert not night and chebyshev_tile_distance(first.navigation.position, second.navigation.position) == distance
    assert perceives(first, second, night=night, tick=state.tick) and perceives(second, first, night=night, tick=state.tick), "the pair must perceive each other at t0"
    return state


def _is_pursuit_tick(me, other_id):
    """True when `me`'s task is the plain pursuit step of the tactical pass (tactical.py:770: ENTITY_MOVE, navigation.movement_mode_set PURSUE, payload target_id + target_position + stale_ticks and NO reason).
    No single field marks that branch alone: PURSUE is also set by PURSUIT_BLOCKED_KITE (tactical.py:651, which carries a reason) and target_id by KITING, BRACKETING, INTERCEPTING and SEEK_COVER (all carry a reason
    and navigate to a tactical point), so the test is the mode plus the absent reason."""
    payload = me.task.payload
    return me.task.work_kind == "ENTITY_MOVE" and me.navigation.movement_mode is MovementMode.PURSUE and payload.get("target_id") == other_id and "reason" not in payload


def _is_intercept_tick(me, other_id):
    """True when `me`'s task is the intercept step of the tactical pass toward `other_id`."""
    payload = me.task.payload
    return me.task.work_kind == "ENTITY_MOVE" and me.navigation.movement_mode is MovementMode.INTERCEPT and payload.get("target_id") == other_id and payload.get("reason") == "INTERCEPTING"


def _run(intercepts=None, attacks=None, before=None, **arena):
    """``(samples, targets_seen, skipped, closest)``; ``closest`` is the least Manhattan distance the two stood apart."""
    state = _arena(**arena)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor(),
                    governor=PinnedNormalGovernor())  # TCK-20261130 (owner #1045 7556612724): the default governor reads live RSS/time (CONSTRAINED at 870 MB in PROD_SMALL), the #1087 CI flake
    samples = []  # (tick, entity id, nav target, opponent position): pursuit ticks only
    targets_seen = {FIRST: set(), SECOND: set()}
    skipped = {FIRST: Counter(), SECOND: Counter()}
    closest = None
    stood = {eid: e.navigation.position for eid, e in state.entities.items()}  # tiles at the start of the tick
    try:
        for tick in range(TICKS):
            kernel.tick_once()
            entities = kernel._state.entities
            started, stood = stood, {eid: e.navigation.position for eid, e in entities.items()}
            for eid, other in ((FIRST, SECOND), (SECOND, FIRST)):
                me, foe = entities[eid], entities[other]
                if before is not None:
                    before[(tick, eid)] = started[other]
                if attacks is not None and me.task.payload.get("action") == "ATTACK" and me.task.payload.get("target_id") == other:
                    attacks.add((tick, eid))  # before the alive filter: the killing swing counts
                if not (me.combat.alive and foe.combat.alive):
                    continue
                apart = abs(me.navigation.position[0] - foe.navigation.position[0]) + abs(me.navigation.position[1] - foe.navigation.position[1])
                closest = apart if closest is None else min(closest, apart)
                if me.navigation.target is None:
                    skipped[eid]["no_target"] += 1
                    continue
                if intercepts is not None and _is_intercept_tick(me, other):
                    intercepts.add((tick, eid))
                elif not _is_pursuit_tick(me, other):  # not a pursuit tick: a retreat, avoid, wander, kite, bracket, intercept or cover target is not a combat objective's target
                    skipped[eid][str(me.task.payload.get("reason") or me.task.payload.get("action") or me.task.work_kind)] += 1
                    continue
                targets_seen[eid].add(me.navigation.target)
                samples.append((tick, eid, me.navigation.target, foe.navigation.position))
    finally:
        kernel.shutdown()
    return samples, targets_seen, skipped, closest


def _no_hard_law_violation(caplog):
    assert not [r.getMessage() for r in caplog.records if "Hard Law Violation" in r.getMessage()]
    assert not [r.getMessage() for r in caplog.records if r.levelno >= 40 and not r.name.startswith("src.observability.alerts")]  # no ERROR from the kernel (the watchdog's alert sink is a timing record)


def _longest_move_under_one_target(samples, eid):
    """The furthest the opponent gets from where it stood when entity ``eid``'s target was set, over CONSECUTIVE pursuit ticks that keep that
    same target. A gap in the pursuit ticks or a new target starts again: a body may lawfully return to an old target later."""
    longest, anchor, last_tick = 0.0, None, None
    for tick, who, target, foe_pos in samples:
        if who != eid:
            continue
        if anchor is None or tick != last_tick + 1 or target != anchor[0]:
            anchor = (target, foe_pos)
        longest = max(longest, abs(foe_pos[0] - anchor[1][0]) + abs(foe_pos[1] - anchor[1][1]))
        last_tick = tick
    return longest


def _assert_lag(samples, intercepts=frozenset()):
    for tick, eid, target, foe_pos in samples:
        lag = abs(target[0] - foe_pos[0]) + abs(target[1] - foe_pos[1])
        assert lag <= (INTERCEPT_LEAD if (tick, eid) in intercepts else MAX_LAG), f"tick {tick}: entity {eid} navigates to {target}, {lag} tiles from the live target {foe_pos}"


def _assert_tracks_a_moving_opponent(samples, pursuer, intercepts=frozenset()):
    mine = [s for s in samples if s[1] == pursuer]
    assert len(mine) >= N_FLOOR, f"entity {pursuer}: {len(mine)} pursuit ticks"
    _assert_lag(mine, intercepts)
    assert len({s[2] for s in mine}) >= 2, "targets never changed: a frozen point"
    assert any(abs(s[3][0] - mine[0][3][0]) + abs(s[3][1] - mine[0][3][1]) >= CLEAR_MOVE for s in mine), f"the opponent of {pursuer} never moved clearly"
    longest = _longest_move_under_one_target(mine, pursuer)
    assert longest < CLEAR_MOVE, f"entity {pursuer} kept one target while its opponent moved {longest} tiles"


def _chase(pursuer, before=None, still=False):
    """``(run, intercepts, attacks)``: intercept steps are sampled for the human chaser only."""
    intercepts, attacks = set(), set()
    run = _run(intercepts=intercepts if pursuer == FIRST else None, attacks=attacks, before=before, left=pursuer, distance=CHASE_DISTANCE, right_hp=FLEEING_HP, still=still)
    return run, intercepts, attacks


def test_two_bodies_that_close_on_each_other_pursue_and_reach_each_other(caplog):
    samples, _, skipped, closest = _run()

    for eid in (FIRST, SECOND):
        assert any(s[1] == eid for s in samples), f"entity {eid} never pursued (skipped: {dict(skipped[eid])})"
    _assert_lag(samples)
    assert closest == 1, f"the two never stood adjacent (closest {closest})"
    _no_hard_law_violation(caplog)


def _off(target, tile):
    return abs(target[0] - tile[0]) + abs(target[1] - tile[1])


@pytest.mark.parametrize("pursuer", [FIRST, SECOND], ids=["the_human_chases", "the_undead_chases"])
def test_navigation_target_tracks_a_fleeing_opponents_live_position(caplog, pursuer):
    before = {}
    (samples, *_), intercepts, _ = _chase(pursuer, before)

    _assert_tracks_a_moving_opponent(samples, pursuer, intercepts)
    if pursuer == FIRST:
        mine = [s for s in samples if s[1] == FIRST]
        offs = [_off(target, before[(tick, FIRST)]) for tick, _, target, _ in mine]
        assert set(offs) <= {0, INTERCEPT_LEAD}, f"a target that is neither the quarry's tile nor the intercept lead from it: {offs}"
        assert offs.count(0) >= N_FLOOR, f"{offs.count(0)} targets on the quarry's tile"
        assert sum(foe_pos != before[(tick, FIRST)] for tick, _, _, foe_pos in mine) >= N_FLOOR, "the quarry did not keep moving"
    _no_hard_law_violation(caplog)


def test_control_a_quarry_that_stands_still_is_targeted_on_its_tile_and_reached(caplog):
    before = {}
    (samples, _, _, closest), _, attacks = _chase(FIRST, before, still=True)

    mine = [s for s in samples if s[1] == FIRST]
    assert mine and all(foe_pos == (10.0 + CHASE_DISTANCE, 10.0) for *_, foe_pos in mine), "the quarry moved"
    offs = [_off(target, foe_pos) for _, _, target, foe_pos in mine]
    assert set(offs) <= {0, INTERCEPT_LEAD} and 0 in offs, f"targets off the standing quarry: {offs}"
    assert closest == 1 and any(eid == FIRST for _, eid in attacks), f"the human never reached and attacked the quarry (closest {closest})"
    _no_hard_law_violation(caplog)


@pytest.mark.parametrize("pursuer", [FIRST, SECOND], ids=["the_human_chases", "the_undead_chases"])
def test_control_a_target_frozen_at_its_first_value_fails_the_chase(pursuer):
    """The run's own samples with the pursuer's target held at its first value: the asserts above must reject them."""
    (samples, *_), intercepts, _ = _chase(pursuer)
    mine = [s for s in samples if s[1] == pursuer]
    frozen = [(tick, who, mine[0][2], foe_pos) for tick, who, _, foe_pos in mine]

    with pytest.raises(AssertionError, match="tiles from the live target|targets never changed|kept one target"):
        _assert_tracks_a_moving_opponent(frozen, pursuer, intercepts)


def test_scenario_is_deterministic():
    assert _run() == _run()
