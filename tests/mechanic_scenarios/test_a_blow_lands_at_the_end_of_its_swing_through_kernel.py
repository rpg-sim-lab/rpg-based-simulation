"""Through the real kernel, default flags: a body stands still for its swing, and the blow lands half an interval after it starts (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING).

An orc beside a human worker, and a human beside a goblin. Between two ticks of the swing the target is put eight tiles away: it is hit all the same. Control: a target that
stays is hit in the same tick."""
from dataclasses import replace
from unittest import mock

import pytest

from src.content.actions import swing_length
from src.content.blow_settings import full_readiness
from src.content.skills import skill_row
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState
from src.engine import walking_clock
from src.engine.blow_time import bar_rate, ticks_between_blows
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import scenario_kernel
from tests.helpers.swing import one_tick_swings, stamina_returns_between_blows

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
# attacker: (kind, faction, archetype, hp, atk); target: (kind, faction, archetype, hp, atk)
PAIRS = {"orc brute": (("orc", "orc_clan", "orc_brute", 500, 18), ("human", "town_council", "village_worker", 160, 1)),
         "human": (("human", "town_council", "adventurer_hero", 500, 12), ("goblin", "goblin_warband", "goblin_raider", 160, 1))}


def _body(eid, x, kind, faction, archetype, hp, atk):
    return make_entity(eid, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=4, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _fight(name, walks_away):
    """The swing's record, the striker's tiles while it lasted, and the tick of the target's first hit."""
    attacker, target = PAIRS[name]
    state = make_state(entities=[_body(ATTACKER, 0, *attacker), _body(TARGET, 1, *target)], tick=1, seed=SEED, world_time=1200)
    kernel = scenario_kernel(state, seed=SEED, flags=FLAGS)
    try:
        for _ in range(60):
            kernel.tick_once()
            record = kernel.state.entities[ATTACKER].action
            if record is not None:
                break
        assert record is not None, "the attacker never started a swing"
        assert ATTACKER not in kernel.state.entities[TARGET].combat.last_hit_attackers, "nothing lands at the start"
        striker = kernel.state.entities[ATTACKER]
        length = swing_length("blow", int(ticks_between_blows(bar_rate(striker))))
        if walks_away:
            gone = kernel.state.entities[TARGET]
            gone = replace(gone, navigation=replace(gone.navigation, position=(9.0, 0.0)))
            kernel._state = replace(kernel.state, entities={**kernel.state.entities, TARGET: gone})
        tiles = [striker.navigation.position]
        while kernel.state.tick <= record.until_tick:
            kernel.tick_once()
            tiles.append(kernel.state.entities[ATTACKER].navigation.position)
        hit = kernel.state.entities[TARGET].combat
        assert ATTACKER in hit.last_hit_attackers
        assert record.until_tick - record.since_tick + 1 == length
        return record, set(tiles), hit.last_hit_tick
    finally:
        kernel.shutdown()


def _blows_of_a_standing_fight(ticks=200):
    """The ticks on which either of two bodies that stand and fight was hit."""
    pair = [make_entity(eid, kind=kind, pos=(float(eid - 1), 0.0), hp=100000, max_hp=100000, atk=12, def_stat=4, readiness=100, attack_range=1,
                        properties={"faction_id": faction, "archetype_id": archetype})
            for eid, (kind, faction, archetype) in ((ATTACKER, ("human", "town_council", "adventurer_hero")), (TARGET, ("goblin", "goblin_warband", "goblin_raider")))]
    kernel = scenario_kernel(make_state(entities=pair, tick=1, seed=SEED, world_time=1200), seed=SEED, flags=FLAGS)
    try:
        hits = set()
        for _ in range(ticks):
            kernel.tick_once()
            hits |= {(eid, body.combat.last_hit_tick) for eid, body in kernel.state.entities.items() if body.combat.last_hit_tick is not None}
        return len(hits)
    finally:
        kernel.shutdown()


def test_two_bodies_that_stand_and_fight_strike_as_often_as_with_a_swing_of_one_tick():
    with one_tick_swings():  # the control: the rate before the swing took time
        instant = _blows_of_a_standing_fight()
    swung = _blows_of_a_standing_fight()
    assert instant > 10 and abs(swung - instant) <= 1, (swung, instant)


@pytest.mark.parametrize("kind, archetype", [("human", "adventurer_hero"), ("goblin", "goblin_raider")])
def test_the_second_of_two_equal_fighters_lands_its_first_blow_at_most_two_ticks_after_the_first(kind, archetype):
    pair = [_body(eid, eid - 1, kind, faction, archetype, 100000, 12) for eid, faction in ((ATTACKER, "town_council"), (TARGET, "goblin_warband"))]
    assert bar_rate(pair[0]) == bar_rate(pair[1]), "the scene needs equal bars"
    kernel = scenario_kernel(make_state(entities=pair, tick=1, seed=SEED, world_time=1200), seed=SEED, flags=FLAGS)
    try:
        first = {}
        for _ in range(60):
            kernel.tick_once()
            for eid, body in kernel.state.entities.items():
                if body.combat.last_hit_tick is not None:
                    first.setdefault(eid, body.combat.last_hit_tick)
        assert set(first) == {ATTACKER, TARGET}, first
        assert max(first.values()) - min(first.values()) <= 2, first
    finally:
        kernel.shutdown()


# The chase: a hungry wolf that has reached a body which walks away from it and never strikes back.
CHASE_SEEDS = (SEED, SEED + 20_000, SEED + 40_000)
CHASE_TICKS = 200
WOLF_AT, WALKER_AT, WALK_TO = (201.0, 0.0), (200.0, 0.0), (0.0, 0.0)
WALKERS = {"person": ("human", "town_council", "village_worker"), "orc": ("orc", "orc_clan", "orc_brute")}


HUNTERS = {"wolf": ("wolf", "wild_beast_pack", "hungry_wolf"), "spider": ("spider", "wild_beast_pack", "cave_spider")}


def _wolf(hunter_kind="wolf"):
    wolf = choosing(_body(ATTACKER, WOLF_AT[0], *HUNTERS[hunter_kind], 300, 20), TARGET)
    navigation = replace(wolf.navigation, target=WALKER_AT, movement_mode=MovementMode.PURSUE,
                         target_purpose=purpose_of(wolf, None, MovementMode.PURSUE), target_gated=True)
    task = replace(wolf.task, work_kind="ENTITY_MOVE", payload={"target_position": WALKER_AT, "target_id": TARGET},
                   held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (TARGET,)), 0))
    return replace(wolf, navigation=navigation, task=task, biological=replace(wolf.biological, hunger=65.0))


def _walking_away(walker):
    """Its walk away, set again before every tick; with an empty bar it never strikes."""
    navigation = replace(walker.navigation, target=WALK_TO, movement_mode=MovementMode.RETREAT,
                         target_purpose=purpose_of(walker, None, MovementMode.RETREAT), target_gated=True)
    task = replace(walker.task, work_kind="ENTITY_MOVE", payload={"target_position": WALK_TO, "reason": "FLEE_THREAT"})
    return replace(walker, navigation=navigation, task=task, combat=replace(walker.combat, readiness=0.0))


def _adjacent(state):
    a, b = (state.entities[i].navigation.position for i in (ATTACKER, TARGET))
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) <= 1


def _blows_on_a_walker(walker_kind, seed, hunter_kind="wolf", arrivals=None):
    """The blows landed on the walker. ``arrivals`` collects, for every step that brought a ready, idle hunter beside the walker, whether a swing had begun one tick later."""
    walker = _body(TARGET, WALKER_AT[0], *WALKERS[walker_kind], 100000, 1)
    state = make_state(entities=[_wolf(hunter_kind), walker],tick=1, seed=seed, world_time=1200, town_center=(900.0, 900.0))
    may_run = walking_clock.may_run
    with mock.patch.object(walking_clock, "may_run", lambda entity: entity.id != TARGET and may_run(entity)):  # the walker walks
        kernel = scenario_kernel(state, seed=seed, flags=FLAGS)
        try:
            hits = set()
            arrived = False
            for _ in range(CHASE_TICKS):
                staged = _walking_away(kernel.state.entities[TARGET])
                kernel._state = replace(kernel.state, entities={**kernel.state.entities, TARGET: staged})
                was_adjacent = _adjacent(kernel.state)
                kernel.tick_once()
                hunter = kernel.state.entities[ATTACKER]
                if arrived and arrivals is not None:
                    arrivals.append(hunter.action is not None)
                arrived = (not was_adjacent and _adjacent(kernel.state) and hunter.action is None and hunter.combat.readiness >= full_readiness()
                           and hunter.navigation.last_moved_tick == kernel.state.tick - 1)
                hit = kernel.state.entities[TARGET].combat
                if ATTACKER in hit.last_hit_attackers:
                    hits.add(hit.last_hit_tick)
            return len(hits)
        finally:
            kernel.shutdown()


def _no_wake_on_arrival():
    """The control of divergence 2.362: the order before it, where the tick after arrival only ended the chase."""
    return mock.patch.object(MovementCandidateSelector, "chase_arrived", staticmethod(lambda entity, state: False))


@pytest.mark.parametrize("hunter_kind", sorted(HUNTERS))
@pytest.mark.parametrize("walker_kind", sorted(WALKERS))
def test_a_hunter_that_arrives_behind_a_walker_begins_a_blow_in_the_next_tick(hunter_kind, walker_kind):
    woken, control = [], []
    blows = sum(_blows_on_a_walker(walker_kind, seed, hunter_kind, woken) for seed in CHASE_SEEDS)
    with _no_wake_on_arrival():
        before = sum(_blows_on_a_walker(walker_kind, seed, hunter_kind, control) for seed in CHASE_SEEDS)
    assert woken and all(woken), (woken, blows, before)
    assert not all(control), (control, blows, before)
    assert blows > before, (blows, before)


@pytest.mark.parametrize("hunter_kind", sorted(HUNTERS))
@pytest.mark.parametrize("walker_kind", sorted(WALKERS))
def test_a_walker_takes_clearly_fewer_blows_than_with_a_swing_of_one_tick(hunter_kind, walker_kind):
    with stamina_returns_between_blows():  # both runs: the question is the swing, not the hunter's breath
        with one_tick_swings():  # the control
            instant = [_blows_on_a_walker(walker_kind, seed, hunter_kind) for seed in CHASE_SEEDS]
        swung = [_blows_on_a_walker(walker_kind, seed, hunter_kind) for seed in CHASE_SEEDS]
    assert min(swung) > 1 and sum(swung) * 4 <= sum(instant) * 3, (swung, instant)


def _brain_turns_of_an_archer_behind_a_wall(hunter_kind, ticks=60):
    """A ranged hunter in reach of a walker it cannot see the way to: the wall between them runs along the whole walk."""
    hunter = replace(_wolf(hunter_kind), combat=replace(_wolf(hunter_kind).combat, range=4))
    hunter = replace(hunter, navigation=replace(hunter.navigation, position=(WALKER_AT[0], 2.0)))
    walker = _body(TARGET, WALKER_AT[0], *WALKERS["person"], 100000, 1)
    wall = {(x, 1): "WALL" for x in range(0, 230)}
    state = make_state(entities=[hunter, walker], tick=1, seed=SEED, world_time=1200, town_center=(900.0, 900.0), terrain=wall)
    turns = []
    decide = TacticalDecisionSystem.evaluate_entity_intent

    def counted(st, entity, *args, **kwargs):
        if entity.id == ATTACKER:
            turns.append(st.tick)
        return decide(st, entity, *args, **kwargs)

    with mock.patch.object(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(counted)):
        kernel = scenario_kernel(state, seed=SEED, flags=FLAGS)
        try:
            for _ in range(ticks):
                kernel._state = replace(kernel.state, entities={**kernel.state.entities, TARGET: _walking_away(kernel.state.entities[TARGET])})
                kernel.tick_once()
        finally:
            kernel.shutdown()
    return len(turns)


@pytest.mark.parametrize("hunter_kind", sorted(HUNTERS))
def test_reach_without_sight_costs_no_brain_turn_in_every_tick(hunter_kind):
    woken = _brain_turns_of_an_archer_behind_a_wall(hunter_kind)
    with _no_wake_on_arrival():
        before = _brain_turns_of_an_archer_behind_a_wall(hunter_kind)
    assert woken <= 30 and woken <= before + 3, (woken, before)


# kind: (faction, victim kind, victim faction)
SKILLED = {"hero": (Faction.HERO_GUILD, "goblin", Faction.MONSTER_HORDE), "orc": (Faction.MONSTER_HORDE, "human", Faction.HERO_GUILD)}
SKILL_ID = "power_strike"


def _skill_blow(kind):
    """The tick the skill started, the tick its target was hit, the record after the first tick and the skill's rest."""
    faction, victim_kind, victim_faction = SKILLED[kind]
    striker = (V2EntityBuilder(ATTACKER).kind(kind).location(10.0, 10.0).identity(faction=faction, learned_skills={SKILL_ID})
               .combat(hp=500, max_hp=500, atk=10, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=50.0)
               .task(work_kind="ENTITY_ACT", payload={"action": "SKILL", "skill_id": SKILL_ID, "target_id": TARGET}).build())
    victim = (V2EntityBuilder(TARGET).kind(victim_kind).location(11.0, 10.0).identity(faction=victim_faction)
              .combat(hp=1000, max_hp=1000, atk=1, def_stat=0, readiness=0.0, attack_range=1).lifecycle(active=True).build())
    kernel = scenario_kernel(AuthoritativeState(tick=5, seed=SEED, entities={ATTACKER: striker, TARGET: victim}), seed=SEED, flags=FLAGS)
    try:
        started = kernel.state.tick
        kernel.tick_once()
        record = kernel.state.entities[ATTACKER].action
        rest = kernel.state.entities[ATTACKER].identity.cooldowns.get(SKILL_ID)
        while kernel.state.entities[TARGET].combat.last_hit_tick is None and kernel.state.tick < started + 30:
            kernel.tick_once()
        return started, kernel.state.entities[TARGET].combat.last_hit_tick, record, rest
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", sorted(SKILLED))
def test_a_skill_aimed_at_a_body_lands_at_the_end_of_its_swing_and_rests_from_its_start(kind):
    rest_ticks = skill_row(SKILL_ID).cooldown
    with one_tick_swings():  # the control
        started, hit_tick, record, rest = _skill_blow(kind)
        assert (hit_tick, record, rest) == (started, None, started + rest_ticks)
    started, hit_tick, record, rest = _skill_blow(kind)
    assert record is not None and (record.what, record.since_tick) == (SKILL_ID, started)
    assert record.until_tick > started and (hit_tick, rest) == (record.until_tick, started + rest_ticks)


@pytest.mark.parametrize("name", sorted(PAIRS))
def test_the_blow_lands_at_the_end_of_the_swing_also_on_a_target_that_walked_away(name):
    for walks_away in (True, False):  # False is the control
        record, tiles, hit_tick = _fight(name, walks_away)
        assert (hit_tick, len(tiles)) == (record.until_tick, 1)
