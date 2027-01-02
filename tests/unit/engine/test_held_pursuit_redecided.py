"""Divergence 2.270 (TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN): a held entity-tracking move goes back to the brain on a cadence, and an approach that does not close
may be answered by letting the quarry come. The two-body shape is the reproduction of the lock (a mutual pursuit from an offset of (1, 1) trades offsets for ever); the four-body shape
takes its positions and targets from a traced tick of urban_political seed 42. The combat-engagement phase is off in these worlds: with it on, identical fighters judge each other "avoid"
and no blow is struck whatever they do, which is its own verdict and not this law. The way-round give-up ends the two-body lock on its own after some tens of ticks, so the mutants are
judged at one cadence and a turn (``SOON``)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content.pursuit_settings import pursuit_settings
from src.core.approach_memory import ApproachMemory, canonical_task
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.core.updates import EntityUpdate, NavigationUpdate, TaskUpdate
from src.engine import movement as movement_module
from src.engine import scheduler as scheduler_module
from src.engine import tactical as tactical_module
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.checkpoint_fields import FIELD_RULES, fill_missing_fields
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.legality import LegalityServiceV2
from src.engine.patches import TaskPatch
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_approach import approach_now, await_quarry_update, press_on_chance, remember_approach
from src.platform.rng import DeterministicRNG
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.judgement import clock

CADENCE = 10
SEEDS = range(20)
BOUND = 6 * CADENCE  # ticks
# Floors, each just below the count measured over SEEDS on 2026-12-15 (20/20 and 19/20 within BOUND, 11/20 within SOON).
WITHIN_BOUND_FLOOR = {(1, 2): 19, (1, 11): 18}
SOON_FLOOR = 10
SOON = CADENCE + 5  # ticks: one cadence, the turn after it and the step and blow that follow


def _fighter(eid, pos, faction, *, attack_range=1, bravery=0.5):
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    entity = (
        V2EntityBuilder(eid)
        .kind("hero" if role == EntityRole.HERO else "monster")
        .location(*pos)
        .identity(role=role, faction=faction)
        .combat(hp=300, max_hp=300, atk=60, def_stat=30, attack_range=attack_range, readiness=100.0, alive=True)
        .lifecycle(active=True)
        .build()
    )
    return replace(entity, identity=replace(entity.identity, personality=replace(entity.identity.personality, bravery=bravery)))


def _memory(quarry_id, distance, quarry_position, own_position, no_gain=0, nearest=None):
    return ApproachMemory(quarry_id, distance, quarry_position, own_position, nearest=distance if nearest is None else nearest, no_gain=no_gain)


def _pursuing(entity, quarry):
    """The held pursuit in the shape the tactical pass writes it (ReflexId.PURSUIT)."""
    pos = quarry.navigation.position
    here = entity.navigation.position
    navigation = replace(entity.navigation, target=pos, movement_mode=MovementMode.PURSUE, target_purpose=purpose_of(entity, None, MovementMode.PURSUE), target_gated=True)
    task = TaskComponent(
        work_kind="ENTITY_MOVE",
        payload={"target_position": pos, "target_id": quarry.id, "recent_positions": [here], "target_identity_source": "legacy_fallback"},
        approach=_memory(quarry.id, int(abs(here[0] - pos[0]) + abs(here[1] - pos[1])), pos, here),
    )
    return replace(entity, navigation=navigation, task=task)


def _state(bodies, pursuits, seed=42):
    entities = {e.id: e for e in bodies}
    for a, b in pursuits:
        entities[a] = _pursuing(entities[a], entities[b])
    return AuthoritativeState(tick=1, seed=seed, entities=entities, feature_flags={"ENABLE_COMBAT_ENGAGEMENT": "OFF"})


def _two_bodies(seed, ids=(1, 2)):
    a, b = ids
    return _state([_fighter(a, (10.0, 10.0), Faction.HERO_GUILD), _fighter(b, (11.0, 11.0), Faction.MONSTER_HORDE)], [(a, b), (b, a)], seed)


def _first_hit(state, ticks=BOUND):
    """The first tick on which any body's hp fell, or None."""
    kernel = Kernel(
        profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(state.seed),
        flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor(),
    )
    try:
        previous = {eid: e.combat.hp for eid, e in state.entities.items()}
        for _ in range(ticks):
            kernel.tick_once()
            now = {eid: e.combat.hp for eid, e in kernel._state.entities.items()}
            if any(now[eid] < previous[eid] for eid in now):
                return kernel._state.tick
            previous = now
        return None
    finally:
        kernel.shutdown()


def _hits_soon():
    """How many of SEEDS land a blow within SOON ticks."""
    return sum(1 for seed in SEEDS if _first_hit(_two_bodies(seed), ticks=SOON) is not None)


@pytest.mark.parametrize("ids", [(1, 2), (1, 11)], ids=["wake_on_different_ticks", "wake_on_the_same_tick"])
def test_two_identical_bodies_break_the_lock_within_a_bound_for_most_seeds(ids):
    """The choice is a seeded draw, so no tick bound holds for every seed. Two identical bodies of bravery 0.5 that wake together keep the lock when both press on or both wait,
    about one wake in two, so a tail of about 1 in 64 beyond six wakes is expected. Measured here: worst 30 ticks when they wake on different ticks (20 of 20 within BOUND);
    when they wake on the same tick, worst 44 among the 19 that land, one seed beyond BOUND."""
    hits = {seed: _first_hit(_two_bodies(seed, ids)) for seed in SEEDS}
    landed = [t for t in hits.values() if t is not None]
    print(f"first hit per seed {hits}; worst {max(landed, default=None)}; within {BOUND} ticks {len(landed)}/{len(hits)}")
    assert len(landed) >= WITHIN_BOUND_FLOOR[ids], f"no hit within {BOUND} ticks for seeds {[s for s, t in hits.items() if t is None]}"


@pytest.fixture
def lock_from_before_the_closing_rules(monkeypatch):
    """The two-body lock as it stood before the closing rules (TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET):
    those rules end a mutual pursuit by themselves, so they are off here for the release and the choice to be what ends it. The controls' 0 show the lock is real."""
    monkeypatch.setattr(movement_module, "came_into_reach", lambda *a: False)
    monkeypatch.setattr(movement_module, "waits_for_claim", lambda *a: False)


@pytest.mark.usefixtures("lock_from_before_the_closing_rules")
def test_the_release_and_the_choice_end_the_lock_within_a_cadence_for_many_seeds():
    soon = _hits_soon()
    print(f"hit within {SOON} ticks: {soon}/{len(SEEDS)}")
    assert soon >= SOON_FLOOR


@pytest.mark.usefixtures("lock_from_before_the_closing_rules")
def test_without_the_cadence_release_no_seed_ends_it_that_soon(monkeypatch):
    # A started engagement also hands both bodies back to their brains, so that wake is off too.
    monkeypatch.setattr(scheduler_module, "fight_was_started", lambda *a: False)
    monkeypatch.setattr(scheduler_module.DeterministicScheduler, "_is_pursuit_woken", staticmethod(lambda *a: False))
    assert _hits_soon() == 0


@pytest.mark.usefixtures("lock_from_before_the_closing_rules")
def test_without_the_wait_choice_the_release_alone_ends_none_that_soon(monkeypatch):
    """The woken brain re-issues the same step: the lock then ends only by the tactical anti-stalemate or the way-round give-up, later than one cadence and one turn."""
    monkeypatch.setattr(tactical_module, "await_quarry_update", lambda *a: None)
    assert _hits_soon() == 0


def test_four_bodies_from_the_traced_cycle_end_the_lock():
    bandit, merchant, town = Faction.HERO_GUILD, Faction.MONSTER_HORDE, Faction.MONSTER_HORDE
    bodies = [_fighter(14, (68.0, 56.0), bandit), _fighter(16, (66.0, 56.0), bandit), _fighter(18, (67.0, 57.0), merchant), _fighter(20, (65.0, 57.0), town)]
    state = _state(bodies, [(14, 18), (16, 18), (18, 16), (20, 16)])
    assert _first_hit(state) is not None


# --- the choice itself ---


def _scene(quarry_pos, *, remembered, distance=2, moved=2, seed=42):
    """A pursuer at (10, 10) on tick 10 whose memory says the quarry stood at ``remembered``, ``distance`` away."""
    me = _fighter(1, (10.0, 10.0), Faction.HERO_GUILD, bravery=0.0)
    quarry = _fighter(2, quarry_pos, Faction.MONSTER_HORDE)
    quarry = replace(quarry, navigation=replace(quarry.navigation, last_moved_tick=None if moved is None else 10 - moved))
    me = replace(me, task=TaskComponent("ENTITY_MOVE", {"target_id": 2}, _memory(2, distance, remembered, (10.0, 10.0))))
    return AuthoritativeState(tick=10, seed=seed, entities={1: me, 2: quarry}), me, quarry


def _decisions(**kwargs):
    """What a timid pursuer does over many seeds: a set of 'wait' / 'press'."""
    out = set()
    for seed in SEEDS:
        state, me, quarry = _scene(seed=seed, **kwargs)
        update = await_quarry_update(state, me, quarry, None)
        out.add("press" if update is None else "wait")
    return out


def test_a_quarry_that_comes_on_may_be_waited_for_and_the_wait_is_a_typed_hold():
    assert _decisions(quarry_pos=(11.0, 11.0), remembered=(11.0, 11.0)) == {"wait", "press"}
    state, me, quarry = next(s for s in (_scene((11.0, 11.0), remembered=(11.0, 11.0), seed=n) for n in SEEDS) if await_quarry_update(s[0], s[1], s[2], None) is not None)
    update = await_quarry_update(state, me, quarry, None)
    assert update.task.payload_set == {"action": "HOLD", "reason": "AWAIT_QUARRY", "target_id": 2}
    assert update.navigation.target_clear and update.navigation.movement_mode_set == MovementMode.HOLD


@pytest.mark.parametrize("kwargs", [
    {"quarry_pos": (12.0, 11.0), "remembered": (11.0, 11.0)},                 # it moved away: a fleeing quarry is still chased
    {"quarry_pos": (11.0, 11.0), "remembered": (11.0, 11.0), "moved": None},  # it stands still
    {"quarry_pos": (11.0, 11.0), "remembered": (11.0, 11.0), "distance": 3},  # the approach is closing
    {"quarry_pos": (10.0, 11.0), "remembered": (10.0, 11.0)},                 # already in reach
    {"quarry_pos": (40.0, 40.0), "remembered": (40.0, 40.0), "distance": 2},  # not perceived: its motion is not observed
], ids=["receding", "standing", "closing", "in_reach", "unperceived"])
def test_otherwise_the_approach_goes_on(kwargs):
    assert _decisions(**kwargs) == {"press"}


def test_remembering_the_approach_keeps_everything_the_move_already_staged():
    state, me, quarry = _scene((11.0, 11.0), remembered=(11.0, 11.0))
    staged = EntityUpdate(entity_id=me.id, navigation=NavigationUpdate(target_clear=True), task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"target_id": quarry.id, "reason": "BRACKETING"}))
    memory = approach_now(state, me, quarry, came_back=False)
    out = remember_approach(staged, memory)
    assert out.task.approach_set == _memory(quarry.id, 2, (11.0, 11.0), (10.0, 10.0), no_gain=1)  # no nearer than before
    assert replace(out.task, approach_set=None) == staged.task and replace(out, task=staged.task) == staged
    assert remember_approach(EntityUpdate(entity_id=me.id), memory).task is None


# --- the count of a chase that does not get nearer (divergence 2.361) ---


def _counted(*, here=(10.0, 10.0), there=(14.0, 10.0), came_back=False, attack_range=1, memory=None):
    me = _fighter(1, here, Faction.HERO_GUILD, attack_range=attack_range)
    quarry = _fighter(2, there, Faction.MONSTER_HORDE)
    me = replace(me, task=TaskComponent("ENTITY_MOVE", {"target_id": 2}, memory))
    state = AuthoritativeState(tick=10, seed=42, entities={1: me, 2: quarry})
    return approach_now(state, me, quarry, came_back)


def _remembered(*, quarry_id=2, nearest=4, no_gain=3, own=(10.0, 10.0)):
    return _memory(quarry_id, nearest, (14.0, 10.0), own, no_gain=no_gain)


@pytest.mark.parametrize("kwargs,nearest,no_gain", [
    ({"memory": None}, 4, 0),
    ({"memory": _remembered(quarry_id=3, nearest=1, no_gain=9)}, 4, 0),
    ({"there": (13.0, 10.0), "memory": _remembered()}, 3, 0),
    ({"memory": _remembered()}, 4, 4),
    ({"there": (16.0, 10.0), "memory": _remembered()}, 4, 4),
    ({"came_back": True, "memory": _remembered(own=(9.0, 10.0))}, 4, 9),
    ({"came_back": True, "memory": _remembered()}, 4, 4),
    ({"there": (13.0, 10.0), "came_back": True, "memory": _remembered(own=(9.0, 10.0))}, 3, 0),
    ({"there": (11.0, 10.0), "memory": _remembered(nearest=1)}, 1, 3),
    ({"attack_range": 4, "memory": _remembered()}, 4, 3),
    ({"memory": _memory(2, 6, (16.0, 10.0), (10.0, 10.0), nearest=2, no_gain=3)}, 2, 3),
], ids=["first", "new_quarry", "new_nearest", "no_gain", "farther", "back_and_forth", "not_stepped", "new_nearest_clears_back_and_forth", "in_reach", "in_ranged_reach", "gains_after_the_quarry_got_away"])
def test_the_count_is_of_decisions_without_a_new_nearest_distance(kwargs, nearest, no_gain):
    out = _counted(**kwargs)
    assert (out.nearest, out.no_gain) == (nearest, no_gain)


def _chased(decisions, quarry_steps):
    """Decide ``decisions`` times for a hunter that walks one tile between two decisions behind a quarry that walks ``quarry_steps[i % len]``. Returns the first reason of a break-off."""
    memory, here, there, recent = None, 10.0, 18.0, []  # near enough to be seen, far enough not to be reached in `decisions`
    for i in range(decisions):
        me = _fighter(1, (here, 10.0), Faction.HERO_GUILD)
        quarry = _fighter(2, (there, 10.0), Faction.MONSTER_HORDE)
        payload = {"target_id": 2, "recent_positions": recent}
        me = choosing(replace(me, task=TaskComponent("ENTITY_MOVE", payload, memory)), 2)
        update = TacticalDecisionSystem.evaluate_entity_intent(AuthoritativeState(tick=1 + i, seed=42, world_time=DAY_WORLD_TIME, entities={1: me, 2: quarry}), me)
        if update.task.payload_set.get("reason") == "STALEMATE_BREAK":
            return i
        memory, recent = update.task.approach_set, update.task.payload_set["recent_positions"]
        here, there = here + 1.0, there + quarry_steps[i % len(quarry_steps)]
    return None


def test_a_chase_that_gains_slowly_is_never_broken_off_and_one_that_does_not_is():
    limit = pursuit_settings().stalemate_no_gain_limit
    assert _chased(19, (1.0, 1.0, 0.0)) is None  # gains a tile in every third decision
    sprint = (0.0,) * 6 + (1.0,) * 4 + (7.0,) + (0.0,) * 7  # two tiles off and no nearer for four decisions, then the quarry sprints away and stands
    assert _chased(18, sprint) is None  # the six tiles won back count nothing, although none of them is a new nearest distance
    assert _chased(19, (1.0,)) == limit + 1  # never gains: broken off on the first decision past the limit


def test_the_braver_presses_on_more_often_within_bounds():
    assert press_on_chance(0.0) == 0.2 < press_on_chance(0.5) == 0.5 < press_on_chance(1.0) == 0.8


# --- reach, memory, checkpoint ---


@pytest.mark.parametrize("attack_range,weather,offset,legal", [
    (1, "CLEAR", (1, 0), True), (1, "CLEAR", (1, 1), False), (4, "CLEAR", (2, 2), True), (4, "STORM", (2, 2), False), (4, "STORM", (2, 0), True),
])
def test_wake_completion_and_legality_read_one_reach(attack_range, weather, offset, legal):
    me = _fighter(1, (10.0, 10.0), Faction.HERO_GUILD, attack_range=attack_range)
    other = _fighter(2, (10.0 + offset[0], 10.0 + offset[1]), Faction.MONSTER_HORDE)
    region = RegionState(id="r", name="r", bounds=(0, 0, 50, 50), weather=weather)
    state = AuthoritativeState(tick=1, seed=42, entities={1: me, 2: other}, regions={"r": region})
    reach = LegalityServiceV2.effective_attack_range(me, state)
    assert LegalityServiceV2.verify_attack_legality(me, other, state)[0] is legal
    assert MovementCandidateSelector._target_in_attack_reach(me, other, state) is legal
    assert MovementCandidateSelector.unengaged_adjacent_hostile(me, state.entities, None, reach, context=clock(False, 1)) is legal


def test_the_memory_lives_only_while_the_move_names_that_quarry():
    me = _pursuing(_fighter(1, (10.0, 10.0), Faction.HERO_GUILD), _fighter(2, (11.0, 11.0), Faction.MONSTER_HORDE))

    def after(update):
        changes = {}
        TaskPatch(entity_id=1, task=update).apply(me, changes)
        return changes.get("task", me.task).approach

    assert after(TaskUpdate(work_kind_set="ENTITY_MOVE")) == me.task.approach  # a re-aim writes no payload
    assert after(TaskUpdate(payload_set={**me.task.payload, "reason": "KITING"})) is None  # a new payload that does not write the memory
    assert after(TaskUpdate(payload_set=me.task.payload, approach_set=me.task.approach)) == me.task.approach
    assert after(TaskUpdate(payload_set={**me.task.payload, "target_id": 3}, approach_set=me.task.approach)) is None
    assert after(TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={})) is None
    assert "approach" not in canonical_task(TaskComponent()) and "approach" in canonical_task(me.task)


def test_a_checkpoint_that_predates_the_memory_restores_with_none():
    state = AuthoritativeState(tick=1, seed=42, entities={1: _fighter(1, (1.0, 1.0), Faction.HERO_GUILD)})
    old_task = TaskComponent.__new__(TaskComponent)
    object.__setattr__(old_task, "work_kind", "ENTITY_ACT")
    object.__setattr__(old_task, "payload", {})
    object.__setattr__(state.entities[1], "task", old_task)
    fill_missing_fields(state, [rule for rule in FIELD_RULES if rule.record == "TaskComponent"])
    assert state.entities[1].task.approach is None
