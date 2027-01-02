"""A defender takes the fight up again when the attacker comes back after its report would have ended (CONFLICT-03, defending one's own side; owner #1093 8067514804).

Real kernel, default flags. The defender and the attacker stand side by side inside a ring of walls from the first tick, and the defender holds its report from that tick.
The attacker neither steps nor strikes: its readiness and readiness speed are 0 and its next step is never due. A change in the middle of a run is made between two runs of the shared runner: one
run's final state is staged and run on.

The attacker comes back: its own state gives no cheap way to leave and return (it cannot act), so it is placed by hand, once away (at ``LEAVE``, into a second ring of walls
far off) and once back (at ``RETURN``, its old tile). The control is the same scene with the renewal of a report by a landed hit switched off.

Its pairs have no predation in either direction, from the kind data, so that nothing but the report can permit the blows after the return: one body of each pair is a
slime or a spirit, whose body model in ``body_models.yaml`` has ``diet: []`` (it can eat no body) and ``edible_as: []`` (no body can eat it). The other is a wolf, because
standing for one's side is a reason only where a wild creature takes part. Both defenders are of kinds that help their own (``defend_weight``): a spider does not. A town
guard would not do against a slime: its town counts a slime within five tiles as a threat, so its fight goal needs no report.

The long unbroken fight is a row of its own with no control: with renewal off that fight goes on too, because the pair's recent hits keep the permission and the step to
defeat the attacker does not end with the report."""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Mapping, Optional, Tuple

import pytest

from src.content.danger_settings import danger_settings
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.held_intent import HeldAction
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine import danger_reports
from src.engine.body_verdicts import can_eat
from src.engine.engagement_hold import engagement_hold_ticks
from src.engine.power_judgement import judge_power
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.scenario import run_scenario
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

ATTACKER, VICTIM, HOLDER = 1, 2, 3
WOLF_PACK, TOWN = "wild_beast_pack", "town_council"
HOLD_AT, BESIDE, FAR_PLACE = (20.0, 10.0), (21.0, 10.0), (90.0, 2.0)
AWAY = (60.0, 10.0)
WALLS = ({(x, y) for x in (19, 20, 21, 22) for y in (9, 10, 11)} - {(20, 10), (21, 10)}) | ({(x, y) for x in (59, 60, 61) for y in (9, 10, 11)} - {(60, 10)})
OPEN_GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, 0, 120, 20))


def _body(body_id: int, at, kind: str, faction: str, archetype: Optional[str], *, hp: int, atk: int, def_stat: int) -> EntityState:
    return make_entity(body_id, kind=kind, pos=at, hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, **({"archetype_id": archetype} if archetype else {})})


def _wolf(body_id: int, at, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, at, "wolf", WOLF_PACK, "hungry_wolf", hp=hp, atk=atk, def_stat=def_stat)


def _spider(body_id: int, at, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, at, "spider", WOLF_PACK, "cave_spider", hp=hp, atk=atk, def_stat=def_stat)


def _spirit(body_id: int, at, *, hp: int, atk: int, def_stat: int) -> EntityState:
    return _body(body_id, at, "spirit", "spirit_court", "spirit_guardian", hp=hp, atk=atk, def_stat=def_stat)


def _guard(*, hp: int = 300, atk: int = 60, def_stat: int = 15) -> EntityState:
    return _body(HOLDER, HOLD_AT, "human", TOWN, "frontier_guard", hp=hp, atk=atk, def_stat=def_stat)


WORKER = _body(VICTIM, (100.0, 2.0), "human", TOWN, "village_worker", hp=100, atk=10, def_stat=0)
# The long fight: the defender's blows are small and the attacker's hp is large, so the attacker outlasts the run while the defender stays the stronger of the two.
ATTACKER_HP, HOLDER_HP, HOLDER_ATK = 500, 1000, 8
# Two kinds of defender: a guard for a townsman a wolf attacked, and a wolf for a packmate a spider attacked.
DEFENCES = {
    "a guard against a wolf": (_wolf(ATTACKER, BESIDE, hp=ATTACKER_HP, atk=12, def_stat=2), WORKER, _guard(hp=HOLDER_HP, atk=HOLDER_ATK)),
    "a wolf against a spider": (_spider(ATTACKER, BESIDE, hp=ATTACKER_HP, atk=12, def_stat=2),
                                _wolf(VICTIM, (100.0, 2.0), hp=45, atk=12, def_stat=2), _wolf(HOLDER, HOLD_AT, hp=HOLDER_HP, atk=HOLDER_ATK, def_stat=15)),
}
_SLIME = _body(ATTACKER, BESIDE, "slime", WOLF_PACK, None, hp=ATTACKER_HP, atk=12, def_stat=2)
# Two kinds of defender against an attacker it cannot eat and that cannot eat it: a wolf for a packmate, and a spirit for another spirit.
RETURNS = {
    "a wolf against a slime": (_SLIME, _wolf(VICTIM, (100.0, 2.0), hp=45, atk=12, def_stat=2), _wolf(HOLDER, HOLD_AT, hp=HOLDER_HP, atk=HOLDER_ATK, def_stat=15)),
    "a spirit against a wolf": (_wolf(ATTACKER, BESIDE, hp=ATTACKER_HP, atk=12, def_stat=2), _spirit(VICTIM, (100.0, 2.0), hp=45, atk=12, def_stat=2),
                                _spirit(HOLDER, HOLD_AT, hp=HOLDER_HP, atk=HOLDER_ATK, def_stat=15)),
}


def _told(attacker: EntityState, victim: EntityState, holder: EntityState) -> AuthoritativeState:
    """The holder starts with one report naming the attacker, about a place it cannot walk to."""
    report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=FAR_PLACE, first_tick=1, last_tick=1, sense=DangerSense.SEEN, source_id=ATTACKER)
    memory = replace(holder.cognition.memory, dangers=(report,))
    attacker = neither_steps_nor_strikes(attacker)
    holder = replace(holder, cognition=replace(holder.cognition, memory=memory))
    state = make_state(entities=(attacker, victim, holder), tick=1, seed=42, world_time=DAY_WORLD_TIME)
    return replace(state, blocked_tiles=set(WALLS), regions={OPEN_GROUND.id: OPEN_GROUND})


def _put(state: AuthoritativeState, bodies, **changes) -> AuthoritativeState:
    return replace(state, entities={**state.entities, **bodies}, _spatial_grid_cache=None, _readonly_cache=None, _readonly_entities_cache=None,
                   _occupancy_map_cache=None, **changes)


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


Stage = Callable[[AuthoritativeState], AuthoritativeState]


def _run(world: AuthoritativeState, *, ticks: int, at: Optional[Mapping[int, Stage]] = None, until: Optional[Callable[[AuthoritativeState], bool]] = None,
         mend: Optional[Stage] = None) -> Tuple[_Tick, ...]:
    """Run ``ticks`` ticks in pieces and join the traces. A piece ends before each tick named in ``at``, and after a tick on which ``until`` holds; the next
    one starts from its final state, staged by ``at[tick]`` or else by ``mend``."""
    at = at or {}
    end = world.tick + ticks
    state, stage, trace = world, None, ()
    while state.tick < end:
        stop = min([tick for tick in at if tick > state.tick] + [end])
        piece = run_scenario(state, ticks=stop - state.tick, stage=stage, observe=lambda _: None, trace=_look, until=until)
        state, trace = piece.final_state, trace + piece.trace
        stage = at.get(state.tick, mend)
    return trace


END = 480  # still day throughout: the run starts at DAY_WORLD_TIME, 600 ticks before night
AFTER_THE_REPORT = 351  # a report never renewed is forgotten at tick 302; this leaves the engagement hold and some
LEAVE, RETURN = 250, AFTER_THE_REPORT  # the attacker is placed away before tick LEAVE and back before tick RETURN
BACK_END = 420


def _blows(trace) -> Tuple[int, ...]:
    """The ticks on which the defender landed a blow."""
    return tuple(t.tick - 1 for t in trace if t.hit_by_holder)


def _place(at) -> Stage:
    def stage(state: AuthoritativeState) -> AuthoritativeState:
        attacker = state.entities[ATTACKER]
        return _put(state, {ATTACKER: replace(attacker, navigation=replace(attacker.navigation, position=at))})

    return stage


@pytest.mark.parametrize("bodies", RETURNS.values(), ids=RETURNS)
def test_a_defender_takes_the_fight_up_again_when_the_attacker_comes_back(bodies, monkeypatch):
    forget, hold = danger_settings().danger_report_forget_ticks, engagement_hold_ticks()
    assert 1 + forget + hold < RETURN and LEAVE + hold < RETURN and RETURN < LEAVE - hold + forget, "the run is laid out for the shipped memory length"
    attacker, _, holder = bodies
    assert not can_eat(attacker, holder) and not can_eat(holder, attacker), "predation would permit the blows without any report"

    moves = {LEAVE: _place(AWAY), RETURN: _place(BESIDE)}
    with one_tick_swings():  # the scene asks whether the report permits blows again: a swing under way when the attacker is placed away would still land
        renewed = _run(_told(*bodies), ticks=BACK_END, at=moves)
        with monkeypatch.context() as patched:
            patched.setattr(danger_reports, "_hit_between", lambda *_: False)
            unrenewed = _run(_told(*bodies), ticks=BACK_END, at=moves)

    for trace in (renewed, unrenewed):
        assert trace[-1].attacker_alive and not any(t.hit_holder for t in trace), "the attacker struck nobody"
        blows = _blows(trace)
        assert blows and blows[0] <= hold, "the fight starts at once"
        assert any(LEAVE - hold <= blow < LEAVE for blow in blows), f"struck shortly before it left: {blows}"
        assert not any(LEAVE <= blow < RETURN for blow in blows), f"out of reach: {blows}"

    again = tuple(blow for blow in _blows(renewed) if blow >= RETURN)
    assert again and again[0] <= RETURN + hold, f"the fight was not taken up again: {_blows(renewed)}"
    assert renewed[-1].reported

    assert not unrenewed[-1].reported
    assert _blows(unrenewed)[-1] < LEAVE, f"the fight was taken up without renewal: {_blows(unrenewed)}"


@pytest.mark.parametrize("bodies", DEFENCES.values(), ids=DEFENCES)
def test_an_unbroken_fight_lasts_past_the_life_of_an_unrenewed_report(bodies):
    """No control: with renewal off this fight goes on as well (see the module docstring)."""
    forget, hold = danger_settings().danger_report_forget_ticks, engagement_hold_ticks()
    assert 1 + forget + hold < AFTER_THE_REPORT < END, "the run is laid out for the shipped memory length"

    assert _run(_told(*bodies), ticks=40) == _run(_told(*bodies), ticks=40, at={21: lambda state: state}), "a cut alone changes the trace"
    fought = _run(_told(*bodies), ticks=END)

    assert fought[-1].attacker_alive and not any(t.hit_holder for t in fought), "only the defender's own blows count here"
    blows = _blows(fought)
    assert blows and blows[0] <= hold, "the fight starts at once"
    assert blows[-1] > AFTER_THE_REPORT, f"last blow {blows[-1]}"
    assert max(later - earlier for earlier, later in zip(blows, (*blows[1:], END))) <= hold, f"the fight broke: {blows}"
    assert fought[-1].reported


LOW_AT = 400


@pytest.mark.parametrize("hp_share, leaves", [(0.4, True), (1.0, False)], ids=["under_half", "whole"])
def test_a_defender_under_half_health_flees_though_its_hits_kept_the_report(hp_share, leaves):
    """The guard is one band above the wolf when whole and level with it under half health. Here the wolf's hp is also put back, to outlast the guard's blows."""
    wolf = _wolf(ATTACKER, BESIDE, hp=100, atk=15, def_stat=4)
    guard = _guard(hp=100, atk=30, def_stat=10)
    world = _told(wolf, WORKER, guard)
    hurt = replace(guard, combat=replace(guard.combat, hp=40))
    assert judge_power(guard, wolf, world).can_overcome and not judge_power(hurt, wolf, world).can_overcome

    def mend(state: AuthoritativeState) -> AuthoritativeState:
        attacker = state.entities[ATTACKER]
        return _put(state, {ATTACKER: replace(attacker, combat=replace(attacker.combat, hp=attacker.combat.max_hp, alive=True))})

    def bitten(state: AuthoritativeState) -> AuthoritativeState:
        """At ``LOW_AT`` the walls go, the guard has this much health and one bite is written into its hit record."""
        state = mend(state)
        holder = state.entities[HOLDER]
        combat = replace(holder.combat, hp=int(holder.combat.max_hp * hp_share), readiness=100.0, last_attacker_id=ATTACKER,
                         last_hit_tick=state.tick, last_hit_damage=6, last_hit_attackers=(ATTACKER,), last_hit_damages=(6,))
        holder = replace(holder, combat=combat, task=guard.task, strategic=guard.strategic, action=None)  # nor the swing it had under way
        return _put(state, {HOLDER: holder}, blocked_tiles=set())

    def wolf_hurt(state: AuthoritativeState) -> bool:
        combat = state.entities[ATTACKER].combat
        return combat.hp < combat.max_hp or not combat.alive

    trace = _run(world, ticks=LOW_AT + 20, at={LOW_AT: bitten}, until=wolf_hurt, mend=mend)
    before = [t for t in trace if t.tick <= LOW_AT]

    assert before[-1].reported, "300 ticks after the report was made it is still held"
    assert any(t.hit_by_holder for t in before), "by the guard's own hits"
    assert any(t.fleeing for t in trace if t.tick > LOW_AT) is leaves
