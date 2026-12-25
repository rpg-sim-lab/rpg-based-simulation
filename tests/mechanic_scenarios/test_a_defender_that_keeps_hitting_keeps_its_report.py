"""A defender that is winning does not drop the fight when its report runs out (CONFLICT-03, defending one's own side; owner #1093 8067514804).

Real kernel, default flags. The defender and the attacker stand side by side inside a ring of walls from the first tick, and the defender holds its report from that tick.
The attacker cannot strike: its readiness is put back to 0 before each tick, and in the long fight that is the only thing put back (no parking, no fresh task or
strategy, no restored hp or needs). The control is the same scene with the renewal of a report by a landed hit switched off."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Optional, Tuple

import pytest

from src.config.profiles import PROD_SMALL
from src.content.danger_settings import danger_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine import danger_reports
from src.engine.engagement_hold import engagement_hold_ticks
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
HOLD_AT, BESIDE, FAR_PLACE = (20.0, 10.0), (21.0, 10.0), (90.0, 2.0)
WALLS = {(x, y) for x in (19, 20, 21, 22) for y in (9, 10, 11)} - {(20, 10), (21, 10)}
OPEN_GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, 0, 120, 20))


def _body(body_id: int, at, kind: str, faction: str, archetype: str, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=at, hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _wolf(body_id: int, at, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, at, "wolf", WOLF_PACK, "hungry_wolf", hp=hp, atk=atk, def_stat=def_stat)


def _guard(*, hp: int = 300, atk: int = 60, def_stat: int = 15) -> EntityState:
    return _body(HOLDER, HOLD_AT, "human", TOWN, "frontier_guard", hp=hp, atk=atk, def_stat=def_stat)


WORKER = _body(VICTIM, (100.0, 2.0), "human", TOWN, "village_worker", hp=100, atk=10, def_stat=0)
# The long fight: the defender's blows are small and the attacker's hp is large, so the attacker outlasts the run while the defender stays the stronger of the two.
ATTACKER_HP, HOLDER_HP, HOLDER_ATK = 500, 1000, 8
# Two kinds of defender: a guard for a townsman a wolf attacked, and a wolf for a packmate a spider attacked.
DEFENCES = {
    "a guard against a wolf": (_wolf(ATTACKER, BESIDE, hp=ATTACKER_HP, atk=12, def_stat=2), WORKER, _guard(hp=HOLDER_HP, atk=HOLDER_ATK)),
    "a wolf against a spider": (_body(ATTACKER, BESIDE, "spider", WOLF_PACK, "cave_spider", hp=ATTACKER_HP, atk=12, def_stat=2),
                                _wolf(VICTIM, (100.0, 2.0), hp=45, atk=12, def_stat=2), _wolf(HOLDER, HOLD_AT, hp=HOLDER_HP, atk=HOLDER_ATK, def_stat=15)),
}


def _told(attacker: EntityState, victim: EntityState, holder: EntityState) -> AuthoritativeState:
    """The holder starts with one report naming the attacker, about a place it cannot walk to."""
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=FAR_PLACE, first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=ATTACKER)
    memory = replace(holder.cognition.memory, dangers=(report,))
    holder = replace(holder, cognition=replace(holder.cognition, memory=memory))
    state = make_state(entities=(attacker, victim, holder), tick=1, seed=42, world_time=DAY_WORLD_TIME)
    return replace(state, blocked_tiles=set(WALLS), regions={OPEN_GROUND.id: OPEN_GROUND})


def _put(state: AuthoritativeState, bodies, **changes) -> AuthoritativeState:
    return replace(state, entities={**state.entities, **bodies}, _spatial_grid_cache=None, _readonly_cache=None, _readonly_entities_cache=None,
                   _occupancy_map_cache=None, **changes)


def _cannot_strike(attacker: EntityState) -> EntityState:
    return replace(attacker, combat=replace(attacker.combat, readiness=0.0))


@dataclass(frozen=True)
class _Tick:
    tick: int
    reported: bool
    hit_by_holder: bool  # on the tick before ``tick``
    hit_holder: bool  # on the tick before ``tick``
    attacker_alive: bool
    fleeing: bool


def _look(state: AuthoritativeState) -> _Tick:
    attacker, holder = state.entities[ATTACKER], state.entities[HOLDER]
    hit = state.tick - 1
    held = holder.task.held_intent
    return _Tick(state.tick, any(d.source_id == ATTACKER for d in holder.cognition.memory.dangers),
                 attacker.combat.last_hit_tick == hit and HOLDER in attacker.combat.last_hit_attackers,
                 holder.combat.last_hit_tick == hit and ATTACKER in holder.combat.last_hit_attackers,
                 attacker.combat.alive, held is not None and held.action is HeldAction.FLEE)


Stage = Callable[[AuthoritativeState], Optional[AuthoritativeState]]


def _run(world: AuthoritativeState, *, ticks: int, stage: Stage) -> Tuple[_Tick, ...]:
    """Tick the real kernel; ``stage(state)`` is what is changed before a tick, None for nothing."""
    kernel = Kernel(profile=PROD_SMALL, state=world, rng=DeterministicRNG(42), flags=dict(DEFAULT_FLAGS), executor=LocalSequentialExecutor(),
                    governor=PinnedNormalGovernor())
    trace = []
    try:
        for _ in range(ticks):
            staged = stage(kernel._state)
            if staged is not None:
                kernel._state = staged
            kernel.tick_once()
            trace.append(_look(kernel._state))
    finally:
        kernel.shutdown()
    return tuple(trace)


def _hold_the_attacker(state: AuthoritativeState) -> AuthoritativeState:
    return _put(state, {ATTACKER: _cannot_strike(state.entities[ATTACKER])})


END = 480  # still day throughout: the run starts at DAY_WORLD_TIME, 600 ticks before night
AFTER_THE_REPORT = 351  # a report never renewed is forgotten at tick 302; this leaves the engagement hold and some


def _blows(trace) -> Tuple[int, ...]:
    """The ticks on which the defender landed a blow."""
    return tuple(t.tick - 1 for t in trace if t.hit_by_holder)


@pytest.mark.parametrize("bodies", DEFENCES.values(), ids=DEFENCES)
def test_a_winning_defender_fights_on_past_the_life_of_its_report(bodies, monkeypatch):
    forget, hold = danger_settings().danger_report_forget_ticks, engagement_hold_ticks()
    assert 1 + forget + hold < AFTER_THE_REPORT < END, "the run is laid out for the shipped memory length"

    fought = _run(_told(*bodies), ticks=END, stage=_hold_the_attacker)
    with monkeypatch.context() as patched:
        patched.setattr(danger_reports, "_hit_between", lambda *_: False)
        unrenewed = _run(_told(*bodies), ticks=END, stage=_hold_the_attacker)

    for trace in (fought, unrenewed):
        assert trace[-1].attacker_alive and not any(t.hit_holder for t in trace), "only the defender's own blows count here"
        assert _blows(trace) and _blows(trace)[0] <= hold, "the fight starts at once"

    blows = _blows(fought)
    assert blows[-1] > AFTER_THE_REPORT, f"last blow {blows[-1]}"
    assert max(later - earlier for earlier, later in zip(blows, (*blows[1:], END))) <= hold, f"the fight broke: {blows}"
    assert fought[-1].reported

    assert not unrenewed[-1].reported
    assert _blows(unrenewed)[-1] <= AFTER_THE_REPORT, f"the fight went on without renewal, last blow {_blows(unrenewed)[-1]}"


LOW_AT = 400


@pytest.mark.parametrize("hp_share, leaves", [(0.4, True), (1.0, False)], ids=["under_half", "whole"])
def test_a_defender_under_half_health_flees_though_its_hits_kept_the_report(hp_share, leaves):
    """The guard is one band above the wolf when whole and level with it under half health. Here the wolf's hp is also put back, to outlast the guard's blows."""
    wolf = _wolf(ATTACKER, BESIDE, hp=100, atk=15, def_stat=4)
    guard = _guard(hp=100, atk=30, def_stat=10)
    world = _told(wolf, WORKER, guard)
    hurt = replace(guard, combat=replace(guard.combat, hp=40))
    assert judge_power(guard, wolf, world).can_overcome and not judge_power(hurt, wolf, world).can_overcome

    def stage(state: AuthoritativeState) -> AuthoritativeState:
        """At ``LOW_AT`` the walls go, the guard has this much health and one bite is written into its hit record."""
        attacker = _cannot_strike(state.entities[ATTACKER])
        attacker = replace(attacker, combat=replace(attacker.combat, hp=attacker.combat.max_hp, alive=True))
        if state.tick != LOW_AT:
            return _put(state, {ATTACKER: attacker})
        holder = state.entities[HOLDER]
        combat = replace(holder.combat, hp=int(holder.combat.max_hp * hp_share), readiness=100.0, last_attacker_id=ATTACKER,
                         last_hit_tick=state.tick, last_hit_damage=6, last_hit_attackers=(ATTACKER,), last_hit_damages=(6,))
        holder = replace(holder, combat=combat, task=guard.task, strategic=guard.strategic)
        return _put(state, {ATTACKER: attacker, HOLDER: holder}, blocked_tiles=set())

    trace = _run(world, ticks=LOW_AT + 20, stage=stage)
    before = [t for t in trace if t.tick <= LOW_AT]

    assert before[-1].reported, "300 ticks after the report was made it is still held"
    assert any(t.hit_by_holder for t in before), "by the guard's own hits"
    assert any(t.fleeing for t in trace if t.tick > LOW_AT) is leaves
