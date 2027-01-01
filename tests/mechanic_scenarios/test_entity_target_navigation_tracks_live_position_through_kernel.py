"""A body that chases an opponent follows the opponent's LIVE position, through the real kernel
(TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES, AC1).

This is a regression guard against the "point frozen at goal-win time" shape the ticket was filed for. A unit test of the resolver cannot see it, because the live path never calls the
resolver for a combat objective.

World: a two-body arena built inside this module from two real compiled bodies of ``frontier_extended`` (seed 42), by ``replace(state, entities={12: first, 44: second})`` and nothing else removed or patched
(no species or faction is changed on a body): e12, a human of the merchant_league, and e44, an undead of undead_remnants, on a clear row of plain tiles, by day.
They are hostile by faction verdict and both PERCEIVE the other at t0 (asserted both ways). Both bodies move, so the target moves after the objective is created. Every need the brain reads is
set to zero at t0 so a need does not send either off the pursuit.

Why not the original pair: ``mechanic_scenario_combat_judgement_withdrawal`` (goblin_scout and orc_warchief) no longer works under PERC-02a (the shared world is unchanged). A goblin is a small body (visibility low) and a
still low-visibility body is never perceived short of touch (best score .132 < .2), so the second never perceived the goblin and never held a navigation target.

What is sampled: PURSUIT ticks (``_is_pursuit_tick``, the plain pursuit branch of the tactical pass), and in the human-chaser arena also INTERCEPTING ticks (``_is_intercept_tick``): since
TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS the quarry no longer pauses between flight legs, so the human reaches it by intercept steps.
A retreat, avoid, wander, kite, bracket or cover target is a point the body navigates to, not the opponent's position, so it is counted in ``skipped`` (by reason) and not sampled.

Three arenas. MEETING is the pair above made EQUAL in what each believes: each has LEARNED (``self_model.knowledge.learned``) that the other's species is as dangerous as its own band
(a band comes from what a body believes of the other's kind, not from the other's combat numbers), both are brave, and they stand four tiles apart, inside the five within which a body is asked
about the fight; the setup asserts that each bids the strike and that it wins. Both pursue, each pursuing body stays within MAX_BODY_GAP of the opponent's live tile (the body is judged, not the stored target: see below), and they reach each other. It carries no count, because since
TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET two bodies that close on each other meet in a few pursuit ticks a side.

The two CHASE arenas carry the count, one per pursuer, a human and an undead, each pair at one pace (the undead's quarry carries a full load, since a person without one outwalks an undead): the other body stands four tiles away (with 56 of 80 hp at t0 before the undead chaser, hurt but never injured, so not
slowed; with the human chaser's own numbers, no bravery, and the same learned belief on both sides before the human), its own brain flees, and the pursuer follows. Nothing is forced
per tick. ``N_FLOOR`` is the owner's number. The chase rows judge the BODY, not the stored navigation target: the target is written again only when the brain is asked, while the movement phase
follows the live quarry. On every pursuit tick the pursuer stands at most MAX_BODY_GAP tiles (Manhattan) from the quarry's live tile, and it steps on while the quarry runs. The control holds the
body at its first stored target and must fail. Reaching and attacking are asserted only in the standing-quarry
control (the eastern body frozen at t0): no chaser here outpaces its quarry by much, so a fleeing quarry in the open is not caught.
"""
from collections import Counter
from contextlib import nullcontext
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content.schema import COMMON_KNOWLEDGE_DANGER_LEVELS
from src.core.calendar import is_night
from src.core.models.inventory import ItemStack
from src.core.movement_modes import MovementMode
from src.core.region_resolution import is_inside_world
from src.core.self_model import LearnedRating
from src.core.species import species_of
from src.core.state import StatusEffectState
from src.engine.appraisal import perceives
from src.engine.decision.danger_reading import read_danger
from src.engine.decision.decide import beats_keeping_away
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.pipeline_phases.kind_experience import DANGER_ASPECT, HURT_BY
from src.engine.power_judgement import judge_power
from src.engine.tile_distance import chebyshev_tile_distance
from src.platform.rng import DeterministicRNG
from tests.helpers.chase import nobody_runs
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories
from tests.helpers.swing import one_tick_swings, stamina_returns_between_blows

WORLD_ID = "frontier_extended"
SEED = 42
TICKS = 60
FIRST, SECOND = 12, 44                   # compiled bodies of frontier_extended s42: a human of the merchant_league (hp80) and an undead of undead_remnants (hp130)
DISTANCE = 4  # MEETING: tiles apart in a row (Chebyshev = Manhattan), inside the five within which each body is asked about the fight
CHASE_DISTANCE, FLEEING_HP = 4, 3  # CHASE: tiles apart, and the standing quarry's health at t0 (the still control)
HURT_QUARRY_HP = 56  # CHASE: the undead chaser's quarry at t0, of 80: hurt, and never injured, so not slowed
N_FLOOR = 9  # pursuit ticks of a chasing body: the owner's number (#715 6974976880)
MAX_BODY_GAP = 3  # MEETING and CHASE: the furthest (Manhattan) a pursuing body may stand from its opponent's live tile
INTERCEPT_LEAD = 2  # how far ahead of the quarry the code aims an intercept
# A body this many tiles (Manhattan) from where it stood at its first pursuit tick has moved clearly.
CLEAR_MOVE = 2
FULL_LOAD = 200  # iron ore, weight 1 each: more than any person carries freely, so the load factor stands at its full 1.4


def _believing_its_equal(me, other, state):
    """``me`` having learned that ``other``'s species is as dangerous as ``me``'s own band: the typed rating, which outweighs the common-knowledge fact."""
    level = COMMON_KNOWLEDGE_DANGER_LEVELS[judge_power(me, other, state).own_band]
    rating = LearnedRating(aspect=DANGER_ASPECT, subject=str(species_of(other)), outcome=HURT_BY, tick=state.tick, level=level)
    return replace(me, self_model=me.self_model.with_learned({**me.self_model.knowledge.learned, rating.key: rating}))


def _with_numbers_of(body, other):
    return replace(body, combat=replace(body.combat, hp=other.combat.hp, max_hp=other.combat.max_hp, atk=other.combat.atk, def_stat=other.combat.def_stat))


def _brave(body, bravery):
    return replace(body, identity=replace(body.identity, personality=replace(body.identity.personality, bravery=bravery)))


def _arena(left=FIRST, distance=DISTANCE, right_hp=None, equal=False, still=False, timid_equal=False, right_loaded=False):
    """The compiled frontier_extended with ONLY the two pair bodies left (``replace(state, entities={...})``), ``left`` at (10, 10) and the other ``distance`` tiles east on a clear row,
    needs zeroed, by day; ``right_hp`` sets the eastern body's health. ``equal`` gives both the western body's fighting numbers, has each believe the other's kind is of its own band and makes both
    brave. ``timid_equal`` gives the eastern body those numbers too and has each believe the other's kind is of its own band, the western body brave and the eastern one timid,
    so the eastern one is in no danger until the other closes."""
    state = compile_world(WORLD_ID, SEED)
    right = SECOND if left == FIRST else FIRST
    first, second = state.entities[left], state.entities[right]
    left_at, right_at = (10.0, 10.0), (10.0 + distance, 10.0)
    assert first.navigation.lodged_in is None and second.navigation.lodged_in is None
    first = replace(first, navigation=replace(first.navigation, position=left_at, target=None, path=[], last_moved_tick=None))
    second = replace(second, navigation=replace(second.navigation, position=right_at, target=None, path=[], last_moved_tick=None))
    # Setup only, at t0 (nothing is forced per tick): both bodies start with every need the brain reads at zero, so a need does not send either one off the pursuit (hunger, sleep_debt, rest_pressure).
    first, second = (replace(e, biological=replace(e.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0)) for e in (first, second))
    if equal:
        first, second = _brave(first, 1.0), _brave(_with_numbers_of(second, first), 1.0)
    if timid_equal:
        first, second = _brave(first, 1.0), _brave(_with_numbers_of(second, first), 0.0)
    if right_hp is not None:
        second = replace(second, combat=replace(second.combat, hp=right_hp))
    if still:  # setup only: the eastern body cannot step or strike (legality.py:207, :289)
        second = replace(second, combat=replace(second.combat, status_effects=[StatusEffectState(kind="frozen")]))
    state = empty_inventories(replace(state, entities={left: first, right: second}))  # the scenario is about the navigation target, not about what the two bodies carry
    first, second = state.entities[left], state.entities[right]
    if right_loaded:  # a full load makes a person (1.25 ticks a tile) as slow as an undead (1.75), so the pair keeps one pace
        second = replace(second, inventory=replace(second.inventory, items=[ItemStack("iron_ore", FULL_LOAD)]))
        state = replace(state, entities={**state.entities, right: second})
    # A compiled world starts at world_time 0, which is night. By night neither body perceives the other (PERC-02a), so neither would hold a target; the scenario runs by day (owner #715 6971973729).
    state = replace(state, world_time=DAY_WORLD_TIME)
    if equal or timid_equal:
        known = {left: _believing_its_equal(first, second, state), right: _believing_its_equal(second, first, state)}
        state = replace(state, entities=known)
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
    if equal or timid_equal:
        for me, other in ((first, second), (second, first)):
            judged = judge_power(me, other, state)
            assert judged.perceived_band == judged.own_band, f"entity {me.id} must believe {other.id} of its own band: {judged}"
            if equal or me is first:
                assert beats_keeping_away(me, other, state, read_danger(me, state)), f"entity {me.id} must bid the strike on {other.id} and it must win"
    if timid_equal:
        assert read_danger(second, state).total == 0, "the timid quarry is in no danger at t0"
    return state


def _is_pursuit_tick(me, other_id):
    """True when `me`'s task is the plain pursuit step of the tactical pass (tactical.py:770: ENTITY_MOVE, navigation.movement_mode_set PURSUE, payload target_id + target_position and NO reason).
    No single field marks that branch alone: PURSUE is also set by PURSUIT_BLOCKED_KITE (tactical.py:651, which carries a reason) and target_id by KITING, BRACKETING, INTERCEPTING and SEEK_COVER (all carry a reason
    and navigate to a tactical point), so the test is the mode plus the absent reason."""
    payload = me.task.payload
    return me.task.work_kind == "ENTITY_MOVE" and me.navigation.movement_mode is MovementMode.PURSUE and payload.get("target_id") == other_id and "reason" not in payload


def _is_intercept_tick(me, other_id):
    """True when `me`'s task is the intercept step of the tactical pass toward `other_id`."""
    payload = me.task.payload
    return me.task.work_kind == "ENTITY_MOVE" and me.navigation.movement_mode is MovementMode.INTERCEPT and payload.get("target_id") == other_id and payload.get("reason") == "INTERCEPTING"


def _run(intercepts=None, attacks=None, injured=None, **arena):
    """``(samples, targets_seen, skipped, closest)``; a sample is ``(tick, entity id, nav target, opponent position, own position)``, ``closest`` the least Manhattan distance the two stood apart."""
    state = _arena(**arena)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED),
                    flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor(),
                    governor=PinnedNormalGovernor())  # TCK-20261130 (owner #1045 7556612724): the default governor reads live RSS/time (CONSTRAINED at 870 MB in PROD_SMALL), the #1087 CI flake
    samples = []  # pursuit ticks only
    targets_seen = {FIRST: set(), SECOND: set()}
    skipped = {FIRST: Counter(), SECOND: Counter()}
    closest = None
    try:
        for tick in range(TICKS):
            kernel.tick_once()
            entities = kernel._state.entities
            for eid, other in ((FIRST, SECOND), (SECOND, FIRST)):
                me, foe = entities[eid], entities[other]
                if injured is not None and any(s.kind == "injured" for s in me.combat.status_effects):
                    injured.add((tick, eid))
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
                samples.append((tick, eid, me.navigation.target, foe.navigation.position, me.navigation.position))
    finally:
        kernel.shutdown()
    return samples, targets_seen, skipped, closest


def _no_hard_law_violation(caplog):
    assert not [r.getMessage() for r in caplog.records if "Hard Law Violation" in r.getMessage()]
    assert not [r.getMessage() for r in caplog.records if r.levelno >= 40 and not r.name.startswith("src.observability.alerts")]  # no ERROR from the kernel (the watchdog's alert sink is a timing record)


def _assert_stays_by_the_opponent(samples):
    for tick, eid, _, foe_pos, own_pos in samples:
        gap = abs(own_pos[0] - foe_pos[0]) + abs(own_pos[1] - foe_pos[1])
        assert gap <= MAX_BODY_GAP, f"tick {tick}: entity {eid} stands at {own_pos}, {gap} tiles from the live opponent {foe_pos}"


def _moved_clearly(positions):
    return any(abs(p[0] - positions[0][0]) + abs(p[1] - positions[0][1]) >= CLEAR_MOVE for p in positions)


def _assert_follows_a_moving_opponent(samples, pursuer):
    mine = [s for s in samples if s[1] == pursuer]
    assert len(mine) >= N_FLOOR, f"entity {pursuer}: {len(mine)} pursuit ticks"
    assert _moved_clearly([s[3] for s in mine]), f"the opponent of {pursuer} never moved clearly"
    for tick, _, _, foe_pos, own_pos in mine:
        gap = abs(own_pos[0] - foe_pos[0]) + abs(own_pos[1] - foe_pos[1])
        assert gap <= MAX_BODY_GAP, f"tick {tick}: entity {pursuer} stands at {own_pos}, {gap} tiles from the live quarry {foe_pos}"
    assert _moved_clearly([s[4] for s in mine]), f"entity {pursuer} never stepped on while its quarry ran"


def _chase(pursuer, still=False, injured=None):
    """``(run, intercepts, attacks)``: intercept steps are sampled for the human chaser only. The fleeing quarry of the human chaser has the chaser's own numbers and is timid: a quarry at
    FLEEING_HP keeps away before the chaser has started, so the chase would begin too far behind. The undead chaser's quarry has HURT_QUARRY_HP."""
    intercepts, attacks = set(), set()
    quarry = {"timid_equal": True} if pursuer == FIRST and not still else {"right_hp": FLEEING_HP if still else HURT_QUARRY_HP, "right_loaded": pursuer == SECOND}
    with nobody_runs() if pursuer == SECOND else nullcontext():  # the slow undead must stay near its quarry, and a hurt human that runs leaves it behind
        run = _run(intercepts=intercepts if pursuer == FIRST else None, attacks=attacks, injured=injured, left=pursuer, distance=CHASE_DISTANCE, still=still, **quarry)
    return run, intercepts, attacks


def test_two_bodies_that_close_on_each_other_pursue_and_reach_each_other(caplog):
    samples, _, skipped, closest = _run(equal=True)

    for eid in (FIRST, SECOND):
        assert any(s[1] == eid for s in samples), f"entity {eid} never pursued (skipped: {dict(skipped[eid])})"
    _assert_stays_by_the_opponent(samples)
    assert closest == 1, f"the two never stood adjacent (closest {closest})"
    _no_hard_law_violation(caplog)


def _off(target, tile):
    return abs(target[0] - tile[0]) + abs(target[1] - tile[1])


@pytest.mark.parametrize("pursuer", [FIRST, SECOND], ids=["the_human_chases", "the_undead_chases"])
def test_navigation_target_tracks_a_fleeing_opponents_live_position(caplog, pursuer):
    injured = set()
    # For the human chaser blows land at once: it stands still for a swing while its quarry runs on, so the body falls further behind than
    # MAX_BODY_GAP for a reason that has nothing to do with which position it follows (5 tiles at tick 16 with a real swing).
    # Its stamina returns between blows for the same reason: a chaser that gets no breath back tires and falls behind.
    human = pursuer == FIRST
    with one_tick_swings() if human else nullcontext(), stamina_returns_between_blows() if human else nullcontext():
        (samples, *_), _, _ = _chase(pursuer, injured=injured)

    if pursuer == SECOND:
        assert not [tick for tick, eid in injured if eid == FIRST], "the quarry became injured"
    _assert_follows_a_moving_opponent(samples, pursuer)
    _no_hard_law_violation(caplog)


def test_control_a_quarry_that_stands_still_is_targeted_on_its_tile_and_reached(caplog):
    (samples, _, _, closest), _, attacks = _chase(FIRST, still=True)

    mine = [s for s in samples if s[1] == FIRST]
    assert mine and all(foe_pos == (10.0 + CHASE_DISTANCE, 10.0) for *_, foe_pos, _ in mine), "the quarry moved"
    offs = [_off(target, foe_pos) for _, _, target, foe_pos, _ in mine]
    assert set(offs) <= {0, INTERCEPT_LEAD} and 0 in offs, f"targets off the standing quarry: {offs}"
    assert closest == 1 and any(eid == FIRST for _, eid in attacks), f"the human never reached and attacked the quarry (closest {closest})"
    _no_hard_law_violation(caplog)


@pytest.mark.parametrize("pursuer", [FIRST, SECOND], ids=["the_human_chases", "the_undead_chases"])
def test_control_a_body_held_at_its_first_target_fails_the_chase(pursuer):
    """The run's own samples with the pursuer's BODY held at its first stored target: the asserts above must reject them."""
    injured = set()
    (samples, *_), _, _ = _chase(pursuer, injured=injured)
    if pursuer == SECOND:
        assert not [tick for tick, eid in injured if eid == FIRST], "the quarry became injured"
    mine = [s for s in samples if s[1] == pursuer]
    held = [(tick, who, target, foe_pos, mine[0][2]) for tick, who, target, foe_pos, _ in mine]

    with pytest.raises(AssertionError, match="tiles from the live quarry|never stepped on"):
        _assert_follows_a_moving_opponent(held, pursuer)


def test_scenario_is_deterministic():
    assert _run() == _run()
