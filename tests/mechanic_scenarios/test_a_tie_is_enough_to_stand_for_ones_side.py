"""AGENCY-07, standing for one's side: against the body a held report names as having struck its side, a body that is only the attacker's equal strikes too,
unless its kind never stands for its side (help value 0).

Small built worlds at midday, real kernel, default flags. The claim is read from the typed hit records as the guard's own blow: in a treatment a hit by the
guard before the attacker ever hit it. The attacker reaches as far as the guard and the world has a region, so it has a flight point: what it does after the
opening blow is its own choice, and only the return-fire row asks that it hits back.
"Waits in view" has no row: there is no held wait action.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.content.warmup import ContentWarmupService
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import (
    AuthoritativeState,
    EntityState,
    PersonalityComponent,
    RegionState,
)
from src.engine import appraisal, hostility
from src.engine.behavior_consumers import get_catalog
from src.engine.body_verdicts import can_eat, faction_hostile, own_side_help_weight
from src.engine.decision import strike_candidates
from src.engine.decision.decide import _can_step
from src.engine.power_judgement import judge_power
from src.engine.side_defence import attacked_my_side, struck_my_side
from src.engine.tactical_destinations import retreat_destination
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
ATTACKER, VICTIM, GUARD = 1, 2, 3
TOWN, WARDENS, WOLF_PACK = "town_council", "forest_wardens", "wild_beast_pack"
REACH = 3
# Where the guard of the raider rows starts. A person takes 1.25 ticks a tile: from 26 on it comes into reach as the raider opens its own fight (tick 9) and
# both strike in one tick; within 5 tiles of the raider it would be a contextual enemy from the start.
NEARER = 25.0
GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, -10, 120, 10))


def _body(body_id: int, x: float, kind: str, faction: str, archetype: str, *, hp: int, max_hp: int, atk: int, def_stat: int, reach: int = 1, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=(x, 0.0), hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=reach,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger), identity=replace(body.identity, personality=PersonalityComponent(bravery=1.0)))


def _guard(atk: int = 18, faction: str = TOWN, x: float = 28.0) -> EntityState:
    return _body(GUARD, x, "human", faction, "frontier_guard", hp=60, max_hp=60, atk=atk, def_stat=4, reach=REACH)


def _wolf(hunger: float = 0.0) -> EntityState:
    return _body(ATTACKER, 19.0, "wolf", WOLF_PACK, "hungry_wolf", hp=45, max_hp=45, atk=16, def_stat=2, reach=REACH, hunger=hunger)


# A raider of a faction that holds no taboo against eating people, which the wardens rate hostile, so no wild creature is in the scene.
RAIDER = _body(ATTACKER, 19.0, "orc", "undead_remnants", "orc_brute", hp=45, max_hp=45, atk=16, def_stat=2, reach=REACH)
WORKER = _body(VICTIM, 20.0, "human", TOWN, "village_worker", hp=12, max_hp=100, atk=10, def_stat=0)


def _world(attacker: EntityState, guard: EntityState, worker: EntityState = WORKER) -> AuthoritativeState:
    return make_state(entities=(attacker, worker, guard), tick=1, seed=42, world_time=DAY_WORLD_TIME, regions={GROUND.id: GROUND})


def _as_built(state: AuthoritativeState) -> AuthoritativeState:
    return state


def _told(state: AuthoritativeState, holders: tuple = (GUARD,)) -> AuthoritativeState:
    """Each of ``holders`` starts with one report that the attacker struck the worker."""
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=WORKER.navigation.position, first_tick=state.tick, last_tick=state.tick,
                          sense=DangerSense.SEEN, source_id=ATTACKER)
    told = {}
    for body_id in holders:
        body = state.entities[body_id]
        told[body_id] = replace(body, cognition=replace(body.cognition, memory=replace(body.cognition.memory, dangers=(report,))))
    return replace(state, entities={**state.entities, **told})


def _hits(state: AuthoritativeState) -> tuple:
    """Who last struck the attacker and the guard."""
    return state.entities[ATTACKER].combat.last_attacker_id, state.entities[GUARD].combat.last_attacker_id


def _opened(trace: tuple) -> bool:
    """True when the guard hit the attacker before the attacker ever hit the guard."""
    for attacker_hit_by, guard_hit_by in trace:
        if guard_hit_by == ATTACKER:
            return False
        if attacker_hit_by == GUARD:
            return True
    return False


def _strikes(trace: tuple) -> bool:
    """True when the guard's own blow ever landed on the attacker."""
    return any(attacker_hit_by == GUARD for attacker_hit_by, _ in trace)


def _strictly_stronger(entity, other, state, perceived=None, band_gap=None) -> bool:
    return band_gap > 0 if band_gap is not None else appraisal.can_overcome(entity, other, state, perceived)


def _assert_attacker_is_free(state: AuthoritativeState) -> None:
    """The attacker reaches as far as the guard and can leave it, so a blow it does not return is its choice."""
    attacker, guard = state.entities[ATTACKER], state.entities[GUARD]
    assert attacker.combat.range >= guard.combat.range
    assert _can_step(attacker, state)
    assert retreat_destination(state, attacker, [guard], purpose_of(attacker, None, MovementMode.RETREAT)) is not None


@contextmanager
def _threshold(rule):
    """The threshold for standing for one's side, replaced where it is read."""
    with pytest.MonkeyPatch.context() as patch:
        for module in (hostility, strike_candidates):
            patch.setattr(module, "strong_enough_to_stand", rule)
        yield


def _tie_rule_off():
    return _threshold(_strictly_stronger)


def _gap(state: AuthoritativeState, holder: int = GUARD) -> int:
    judged = judge_power(state.entities[holder], state.entities[ATTACKER], state)
    return judged.own_band - judged.perceived_band


def test_a_guard_that_is_the_wolfs_equal_strikes_the_wolf_that_attacked_a_townsman():
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        assert _gap(state) == 0 and not state.entities[GUARD].cognition.memory.dangers
        return True

    result = run_with_control(lambda: _world(_wolf(hunger=85.0), _guard()), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=_as_built,
                              control_rule_off=_tie_rule_off, check_setup=check_setup)

    assert _opened(result.treatment.trace), f"the guard never opened: {result.treatment.trace[-1]}"
    assert not _strikes(result.control.trace)


def test_a_weaker_guard_does_not_strike_that_wolf():
    """The control is the same scene with a guard that is the wolf's equal."""
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        assert _gap(state) == (-1 if arm == "treatment" else 0)
        return True

    def weak(state: AuthoritativeState) -> AuthoritativeState:
        guard = state.entities[GUARD]
        return replace(state, entities={**state.entities, GUARD: replace(guard, combat=replace(guard.combat, atk=6))})

    result = run_with_control(lambda: _world(_wolf(hunger=85.0), _guard()), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=weak,
                              stage_control=_as_built, check_setup=check_setup)

    assert not _strikes(result.treatment.trace)
    assert _opened(result.control.trace), f"the equal guard never opened: {result.control.trace[-1]}"


def test_an_equal_guard_leaves_a_wolf_that_struck_nobody():
    """The control is the same scene with a report that names the wolf."""
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        assert _gap(state) == 0 and bool(state.entities[GUARD].cognition.memory.dangers) is (arm == "control")
        return True

    result = run_with_control(lambda: _world(_wolf(), _guard()), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=_as_built,
                              stage_control=_told, check_setup=check_setup)

    assert not _strikes(result.treatment.trace)
    assert _opened(result.control.trace), f"the guard never opened: {result.control.trace[-1]}"


def test_an_equal_guard_strikes_first_at_a_raider_that_could_eat_it():
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        guard, raider = state.entities[GUARD], state.entities[ATTACKER]
        assert _gap(state) == 0 and can_eat(raider, guard)
        assert struck_my_side(guard, raider, state.entities) and not attacked_my_side(guard, raider, state.entities), "no wild creature in the scene"
        assert faction_hostile(guard, raider, night=False, tick=state.tick), "the factions permit the pair"
        return True

    worker = replace(WORKER, identity=replace(WORKER.identity, properties={**WORKER.identity.properties, "faction_id": WARDENS}))
    result = run_with_control(lambda: _world(RAIDER, _guard(faction=WARDENS, x=NEARER), worker), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=_told,
                              control_rule_off=_tie_rule_off, check_setup=check_setup)

    assert _opened(result.treatment.trace), f"the guard never opened: {result.treatment.trace[-1]}"
    assert not _strikes(result.control.trace)


def test_an_attacker_as_strong_as_the_guard_returns_its_fire():
    """The raider row with the raider given the guard's hp, attack and defence: the control arm is the tie rule off."""
    strong = _body(ATTACKER, 19.0, "orc", "undead_remnants", "orc_brute", hp=60, max_hp=60, atk=18, def_stat=4, reach=REACH)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        assert _gap(state) == 0
        return True

    worker = replace(WORKER, identity=replace(WORKER.identity, properties={**WORKER.identity.properties, "faction_id": WARDENS}))
    result = run_with_control(lambda: _world(strong, _guard(faction=WARDENS, x=NEARER), worker), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=_told,
                              control_rule_off=_tie_rule_off, check_setup=check_setup)

    assert _opened(result.treatment.trace), f"the guard never opened: {result.treatment.trace[-1]}"
    assert any(guard_hit_by == ATTACKER for _, guard_hit_by in result.treatment.trace), f"the attacker never hit back: {result.treatment.trace[-1]}"
    assert not _strikes(result.control.trace)


def test_a_wolf_that_is_the_attackers_equal_strikes_for_its_packmate():
    """The second kind: a wolf holds the report that a person it could be eaten by struck a wolf of its own."""
    person = _body(ATTACKER, 19.0, "human", TOWN, "village_worker", hp=45, max_hp=45, atk=16, def_stat=2, reach=REACH)
    packmate = replace(_wolf(), id=VICTIM, navigation=replace(_wolf().navigation, position=(20.0, 0.0)), combat=replace(_wolf().combat, range=1))
    holder = _body(GUARD, 28.0, "wolf", WOLF_PACK, "hungry_wolf", hp=45, max_hp=45, atk=16, def_stat=2, reach=REACH)

    def told(state: AuthoritativeState) -> AuthoritativeState:
        return _told(replace(state, entities={**state.entities, VICTIM: packmate}))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        _assert_attacker_is_free(state)
        assert _gap(state) == 0 and can_eat(state.entities[ATTACKER], state.entities[GUARD])
        assert attacked_my_side(state.entities[GUARD], state.entities[ATTACKER], state.entities)
        return True

    result = run_with_control(lambda: _world(person, holder, packmate), ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=told,
                              control_rule_off=_tie_rule_off, check_setup=check_setup)

    assert _opened(result.treatment.trace), f"the wolf never opened: {result.treatment.trace[-1]}"
    assert not _strikes(result.control.trace)


GUARDS = (GUARD, 4, 5)


def test_three_guards_who_see_each_other_strike_a_wolf_one_band_above_each_of_them():
    """The control is the same scene with one guard alone. The wolf is fed, so no guard is ever struck first and returns a blow."""
    guards = tuple(replace(_guard(atk=6), id=body_id, navigation=replace(_guard().navigation, position=(28.0, y))) for body_id, y in zip(GUARDS, (0.0, 1.0, -1.0)))

    def world() -> AuthoritativeState:
        return make_state(entities=(_wolf(), WORKER, *guards), tick=1, seed=42, world_time=DAY_WORLD_TIME, regions={GROUND.id: GROUND})

    def alone(state: AuthoritativeState) -> AuthoritativeState:
        return _told(replace(state, entities={k: v for k, v in state.entities.items() if k not in GUARDS[1:]}))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert [_gap(state, g) for g in GUARDS if g in state.entities] == ([0, 0, 0] if arm == "treatment" else [-1])
        return True

    def blows(state: AuthoritativeState):
        return state.entities[ATTACKER].combat.last_attacker_id

    result = run_with_control(world, ticks=TICKS, observe=blows, trace=blows, stage_treatment=lambda state: _told(state, GUARDS), stage_control=alone,
                              check_setup=check_setup)

    assert any(striker in GUARDS for striker in result.treatment.trace), "no guard landed a blow"
    assert not any(striker in GUARDS for striker in result.control.trace), "one guard alone struck"


def test_a_walled_in_guard_strikes_the_equal_wolf_beside_it_that_struck_its_side():
    """Cornered, and fed wolf: without the tie rule the guard never strikes. The wolf is walled in too: a step away from the guard would draw a free
    swing, a blow the guard does not choose."""
    wolf = _body(ATTACKER, 27.0, "wolf", WOLF_PACK, "hungry_wolf", hp=45, max_hp=45, atk=16, def_stat=2)

    def world() -> AuthoritativeState:
        return make_state(entities=(wolf, WORKER, _guard()), tick=1, seed=42, world_time=DAY_WORLD_TIME, regions={GROUND.id: GROUND},
                          blocked_tiles={(29.0, 0.0), (28.0, 1.0), (28.0, -1.0), (26.0, 0.0), (27.0, 1.0), (27.0, -1.0)})

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        guard = state.entities[GUARD]
        assert _gap(state) == 0 and can_eat(state.entities[ATTACKER], guard) and not _can_step(guard, state)
        assert not _can_step(state.entities[ATTACKER], state)
        return True

    result = run_with_control(world, ticks=TICKS, observe=_hits, trace=_hits, stage_treatment=_told, control_rule_off=_tie_rule_off, check_setup=check_setup)

    assert _opened(result.treatment.trace), f"the guard never opened: {result.treatment.trace[-1]}"
    assert not _strikes(result.control.trace)


@pytest.mark.parametrize("help_value, opens", [(0.0, False), (0.5, True)], ids=["help_value_0", "help_value_0.5"])
def test_a_cave_spider_opens_on_the_equal_wolf_that_struck_a_spider_only_with_a_help_value(monkeypatch, help_value, opens):
    """The wolf is fed and comes for nobody: a hungry one that comes for an equal spider is fled from at any help value."""
    warmup = ContentWarmupService.warmup

    def warmup_then_weigh(repo=None):
        """A kernel loads and installs its own catalog when it is built, so the weight is set on each catalog right after that."""
        warmup(repo)
        archetypes = get_catalog().entity_archetypes
        monkeypatch.setitem(archetypes, "cave_spider", archetypes["cave_spider"].model_copy(update={"defend_weight": help_value}))

    monkeypatch.setattr(ContentWarmupService, "warmup", staticmethod(warmup_then_weigh))
    ContentWarmupService.warmup()
    holder = _body(GUARD, 28.0, "spider", WOLF_PACK, "cave_spider", hp=45, max_hp=45, atk=16, def_stat=2, reach=REACH)
    # Another spider was struck, and stands out of the wolf's way.
    other_spider = replace(holder, id=VICTIM, navigation=replace(holder.navigation, position=(80.0, 0.0)))
    wolf = _wolf()

    staged = _told(_world(wolf, holder, other_spider))
    body, attacker = staged.entities[GUARD], staged.entities[ATTACKER]
    assert own_side_help_weight(body) == help_value and _gap(staged) == 0 and can_eat(attacker, body)
    assert attacked_my_side(body, attacker, staged.entities)

    result = run_scenario(staged, ticks=TICKS, observe=_hits, trace=_hits)

    assert own_side_help_weight(body) == help_value, "the run read another help value"
    assert _opened(result.trace) is opens, f"opened={_opened(result.trace)}: {result.trace[-1]}"
