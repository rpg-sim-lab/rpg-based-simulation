"""A landed hit between a defender and the attacker its report names keeps the report (CONFLICT-03, defending one's own side; owner #1093 8067514804).

Real kernel, default flags. The defender and the attacker stand side by side inside a ring of walls. Between ticks the scene is put back: the attacker stands beside the
defender only inside the hit windows and far off outside them, hp and needs are restored so nobody dies, sleeps or eats, and readiness is held at 0 for the body that
must not strike. The control differs only in the windows."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Sequence, Tuple

import pytest

from src.config.profiles import PROD_SMALL
from src.content.danger_settings import danger_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.power_judgement import judge_power
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import DEFAULT_FLAGS

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

ATTACKER, VICTIM, HOLDER = 1, 2, 3
WOLF_PACK, TOWN = "wild_beast_pack", "town_council"
HOLD_AT, BESIDE, PARKED, FAR_PLACE = (20.0, 10.0), (21.0, 10.0), (110.0, 10.0), (90.0, 2.0)
WALLS = {(x, y) for x in (19, 20, 21, 22) for y in (9, 10, 11)} - {(20, 10), (21, 10)}
OPEN_GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, 0, 120, 20))
FIRST, SECOND = (200, 250), (450, 500)


def _body(body_id: int, at, kind: str, faction: str, archetype: str, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=at, hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _wolf(body_id: int, at, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, at, "wolf", WOLF_PACK, "hungry_wolf", hp=hp, atk=atk, def_stat=def_stat)


def _guard(*, hp: int = 300, atk: int = 60, def_stat: int = 15) -> EntityState:
    return _body(HOLDER, HOLD_AT, "human", TOWN, "frontier_guard", hp=hp, atk=atk, def_stat=def_stat)


WORKER = _body(VICTIM, (100.0, 2.0), "human", TOWN, "village_worker", hp=100, atk=10, def_stat=0)
# Two kinds of defender: a guard for a townsman a wolf attacked, and a wolf for a packmate a spider attacked.
DEFENCES = {
    "a guard against a wolf": (_wolf(ATTACKER, BESIDE, hp=200, atk=12, def_stat=2), WORKER, _guard()),
    "a wolf against a spider": (_body(ATTACKER, BESIDE, "spider", WOLF_PACK, "cave_spider", hp=200, atk=12, def_stat=2),
                                _wolf(VICTIM, (100.0, 2.0), hp=45, atk=12, def_stat=2), _wolf(HOLDER, HOLD_AT, hp=300, atk=60, def_stat=15)),
}


def _told(attacker: EntityState, victim: EntityState, holder: EntityState) -> AuthoritativeState:
    """The holder starts with one report naming the attacker, about a place it cannot walk to."""
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=FAR_PLACE, first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=ATTACKER)
    memory = replace(holder.cognition.memory, dangers=(report,))
    holder = replace(holder, cognition=replace(holder.cognition, memory=memory))
    state = make_state(entities=(attacker, victim, holder), tick=1, seed=42, world_time=DAY_WORLD_TIME)
    return replace(state, blocked_tiles=set(WALLS), regions={OPEN_GROUND.id: OPEN_GROUND})


def _put(state: AuthoritativeState, bodies, **changes) -> AuthoritativeState:
    return replace(state, entities={**state.entities, **bodies}, world_time=DAY_WORLD_TIME, _spatial_grid_cache=None, _readonly_cache=None,
                   _readonly_entities_cache=None, _occupancy_map_cache=None, **changes)


def _restored(body: EntityState, start: EntityState, at, readiness: float) -> EntityState:
    combat = replace(body.combat, hp=body.combat.max_hp, alive=True, readiness=readiness)
    return replace(body, combat=combat, biological=start.biological, stamina=start.stamina, navigation=replace(body.navigation, position=at))


def _in(tick: int, windows: Sequence[Tuple[int, int]]) -> bool:
    return any(low <= tick < high for low, high in windows)


@dataclass(frozen=True)
class _Tick:
    tick: int
    reported: bool
    hit_by_holder: bool  # this tick
    hit_holder: bool  # this tick
    gap: float
    fleeing: bool


def _look(state: AuthoritativeState) -> _Tick:
    attacker, holder = state.entities[ATTACKER], state.entities[HOLDER]
    hit = state.tick - 1
    gap = sum(abs(a - b) for a, b in zip(attacker.navigation.position, holder.navigation.position))
    held = holder.task.held_intent
    return _Tick(state.tick, any(d.source_id == ATTACKER for d in holder.cognition.memory.dangers),
                 attacker.combat.last_hit_tick == hit and HOLDER in attacker.combat.last_hit_attackers,
                 holder.combat.last_hit_tick == hit and ATTACKER in holder.combat.last_hit_attackers,
                 gap, held is not None and held.action is HeldAction.FLEE)


def _run(world: AuthoritativeState, *, ticks: int, windows, holder_strikes: bool = True, attacker_strikes: bool = False, stage=None) -> Tuple[_Tick, ...]:
    """Tick the real kernel, putting the scene back before each tick; ``stage(state)`` replaces that from the tick it returns a state."""
    kernel = Kernel(profile=PROD_SMALL, state=world, rng=DeterministicRNG(42), flags=dict(DEFAULT_FLAGS), executor=LocalSequentialExecutor(),
                    governor=PinnedNormalGovernor())
    trace = []
    try:
        for _ in range(ticks):
            state = kernel._state
            staged = None if stage is None else stage(state)
            if staged is None:
                attacker, victim, holder = (state.entities[i] for i in (ATTACKER, VICTIM, HOLDER))
                at = BESIDE if _in(state.tick, windows) else PARKED
                attacker = _restored(attacker, world.entities[ATTACKER], at, 100.0 if attacker_strikes else 0.0)
                if attacker_strikes:
                    attacker = replace(attacker, biological=replace(attacker.biological, hunger=85.0))
                if state.tick in {low for low, _ in windows}:  # a fresh turn of mind as each window opens
                    holder = replace(holder, task=world.entities[HOLDER].task, strategic=world.entities[HOLDER].strategic)
                staged = _put(state, {
                    ATTACKER: attacker,
                    VICTIM: _restored(victim, world.entities[VICTIM], world.entities[VICTIM].navigation.position, 0.0),
                    HOLDER: _restored(holder, world.entities[HOLDER], HOLD_AT, 100.0 if holder_strikes else 0.0),
                })
            kernel._state = staged
            kernel.tick_once()
            trace.append(_look(kernel._state))
    finally:
        kernel.shutdown()
    return tuple(trace)


def _at(trace, tick: int) -> _Tick:
    return next(t for t in trace if t.tick == tick)


@pytest.mark.parametrize("bodies", DEFENCES.values(), ids=DEFENCES)
def test_a_defender_still_landing_hits_keeps_its_report_and_one_that_stopped_forgets(bodies):
    forget = danger_settings().danger_report_forget_ticks
    assert FIRST[1] + forget <= 550 and SECOND[0] + forget > 700, "the windows are laid out for the shipped memory length"

    fought = _run(_told(*bodies), ticks=700, windows=(FIRST, SECOND))
    stopped = _run(_told(*bodies), ticks=600, windows=(FIRST,))

    for trace, windows in ((fought, (FIRST, SECOND)), (stopped, (FIRST,))):
        for window in windows:
            assert any(t.hit_by_holder and _in(t.tick - 1, (window,)) for t in trace), f"no hit of its own in {window}"
        assert not any(t.hit_holder for t in trace), "only the defender's own blows count here"
    assert _at(fought, 700).reported
    assert _at(stopped, 500).reported and not _at(stopped, 560).reported


def test_a_hit_the_defender_only_takes_keeps_its_report():
    weak = _guard(hp=100, atk=10, def_stat=0)
    bodies = _wolf(ATTACKER, BESIDE, hp=200, atk=25, def_stat=8), WORKER, weak

    bitten = _run(_told(*bodies), ticks=400, windows=(FIRST,), holder_strikes=False, attacker_strikes=True)
    left_alone = _run(_told(*bodies), ticks=400, windows=(), holder_strikes=False, attacker_strikes=True)

    assert any(t.hit_holder for t in bitten) and not any(t.hit_by_holder for t in bitten)
    assert _at(bitten, 400).reported
    assert not left_alone[-1].reported and not any(t.hit_holder for t in left_alone)


LOW_AT = 400


@pytest.mark.parametrize("hp_share, leaves", [(0.4, True), (1.0, False)], ids=["under_half", "whole"])
def test_a_defender_under_half_health_flees_though_its_hits_kept_the_report(hp_share, leaves):
    """The guard is one band above the wolf when whole and level with it under half health. Both arms keep the report by the same hits."""
    wolf = _wolf(ATTACKER, BESIDE, hp=100, atk=15, def_stat=4)
    guard = _guard(hp=100, atk=30, def_stat=10)
    world = _told(wolf, WORKER, guard)
    hurt = replace(guard, combat=replace(guard.combat, hp=40))
    assert judge_power(guard, wolf, world).can_overcome and not judge_power(hurt, wolf, world).can_overcome

    def bitten(state: AuthoritativeState):
        """From ``LOW_AT`` the walls are gone, the guard has this much health and has just been bitten."""
        if state.tick < LOW_AT:
            return None
        attacker, holder = state.entities[ATTACKER], state.entities[HOLDER]
        combat = replace(holder.combat, last_attacker_id=ATTACKER, last_hit_tick=state.tick, last_hit_damage=6, last_hit_attackers=(ATTACKER,),
                         last_hit_damages=(6,))
        if state.tick == LOW_AT:
            combat = replace(combat, hp=int(combat.max_hp * hp_share), readiness=100.0)
            holder = replace(holder, task=guard.task, strategic=guard.strategic)
            attacker = _restored(attacker, wolf, BESIDE, 0.0)
        else:
            attacker = replace(attacker, combat=replace(attacker.combat, hp=attacker.combat.max_hp, readiness=0.0))
        return _put(state, {ATTACKER: attacker, HOLDER: replace(holder, combat=combat)}, blocked_tiles=set())

    trace = _run(world, ticks=LOW_AT + 20, windows=(FIRST,), stage=bitten)

    assert any(t.hit_by_holder and t.tick <= LOW_AT for t in trace), "the report was kept by the guard's own hits"
    assert _at(trace, LOW_AT).reported, "300 ticks after the report was made it is still held"
    after = [t for t in trace if t.tick > LOW_AT]
    assert any(t.fleeing for t in after) is leaves
