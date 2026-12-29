"""CONFLICT-03, defending one's own side: a body that knows another attacked one of its own may strike it when either of the two is a wild creature.

Every body stands on one line in a small built world at midday, with the real kernel and default flags. The strike is read from the attacker's typed hit record.
In the first scenes the attacker bites because it is hungry; the control is the same scene with the attacker fed, so it bites nobody and nobody strikes it.
In the second scenes the holder starts with one report and the attacker is fed; the control differs only in what that report says.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

import pytest

from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.engine.power_judgement import judge_power
from src.engine.side_defence import attacked_my_side
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import (
    Arm,
    ScenarioRun,
    Stage,
    run_scenario,
    run_with_control,
)
from tests.mechanic_scenarios.test_entity_target_navigation_tracks_live_position_through_kernel import (
    FULL_LOAD,
)

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
HUNTING_HUNGER = 40.0  # from here on a body may hunt the other as food, which is another reason to strike
ATTACKER, VICTIM, HOLDER = 1, 2, 3
WOLF_PACK, TOWN = "wild_beast_pack", "town_council"
AT_PEACE_WITH_WOLVES = "swamp_tribe"


def _body(body_id: int, x: float, kind: str, faction: str, archetype: str, *, hp: int, max_hp: int, atk: int, def_stat: int, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=(x, 0.0), hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _wolf(body_id: int, x: float, hp: int = 45, max_hp: int = 45, atk: int = 12, def_stat: int = 2, hunger: float = 0.0) -> EntityState:
    return _body(body_id, x, "wolf", WOLF_PACK, "hungry_wolf", hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, hunger=hunger)


def _guard(x: float, faction: str = TOWN, atk: int = 60, def_stat: int = 15) -> EntityState:
    return _body(HOLDER, x, "human", faction, "frontier_guard", hp=300, max_hp=300, atk=atk, def_stat=def_stat)


def _worker(faction: str) -> EntityState:
    return _body(VICTIM, 20.0, "human", faction, "village_worker", hp=12, max_hp=100, atk=10, def_stat=0)


def _world(*bodies: EntityState) -> AuthoritativeState:
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME)


@dataclass(frozen=True)
class _Seen:
    """After one tick: who struck the attacker last, how far the holder stands from it, how hungry the holder is, whether the victim was struck, and who the holder struck."""
    attacker_hit_by: Optional[int]
    gap: float
    holder_hunger: float
    victim_hit_by: Optional[int]


def _look(state: AuthoritativeState) -> _Seen:
    attacker, victim, holder = (state.entities[i] for i in (ATTACKER, VICTIM, HOLDER))
    gap = sum(abs(a - b) for a, b in zip(attacker.navigation.position, holder.navigation.position))
    return _Seen(attacker.combat.last_attacker_id, gap, holder.biological.hunger, victim.combat.last_attacker_id)


def _struck(run: ScenarioRun) -> bool:
    assert max(s.holder_hunger for s in run.trace) < HUNTING_HUNGER, "the holder never hunts for food"
    return any(s.attacker_hit_by == HOLDER for s in run.trace)


def _fed_attacker(state: AuthoritativeState) -> AuthoritativeState:
    body = state.entities[ATTACKER]
    return replace(state, entities={**state.entities, ATTACKER: replace(body, biological=replace(body.biological, hunger=0.0))})


def _as_built(state: AuthoritativeState) -> AuthoritativeState:
    return state


# The holder stands in sight of the attacker and out of its reach. People and a wolf stand in the holder's place, and a wolf and a person in the attacker's.
BITES = {
    "a guard for a neighbour": (_wolf(ATTACKER, 19.0, hunger=85.0), _worker(TOWN), _guard(28.0)),
    "a guard for a merchant": (_wolf(ATTACKER, 19.0, hunger=85.0), _worker("merchant_league"), _guard(28.0)),
    "a guard at peace with wolves for one of its own": (_wolf(ATTACKER, 19.0, hunger=85.0), _worker(AT_PEACE_WITH_WOLVES), _guard(28.0, AT_PEACE_WITH_WOLVES)),
    "a wolf for its packmate": (_body(ATTACKER, 19.0, "human", TOWN, "village_worker", hp=60, max_hp=100, atk=14, def_stat=2, hunger=85.0),
                                _wolf(VICTIM, 20.0, hp=15), _wolf(HOLDER, 25.0, hp=300, max_hp=300, atk=60, def_stat=15)),
}


@pytest.mark.parametrize("bodies", BITES.values(), ids=BITES)
def test_a_body_strikes_the_one_that_attacked_its_own_side(bodies):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert set(state.entities) == {ATTACKER, VICTIM, HOLDER} and all(b.combat.alive for b in state.entities.values())
        assert (state.entities[ATTACKER].biological.hunger > HUNTING_HUNGER) is (arm == "treatment"), "the attacker is hungry in the treatment only"
        assert judge_power(state.entities[HOLDER], state.entities[ATTACKER], state).can_overcome, "the holder judges it can win"
        assert _look(state).gap > 1 and not state.entities[HOLDER].cognition.memory.dangers, "out of reach, and it knows of nothing yet"
        return True

    result = run_with_control(lambda: _world(*bodies), ticks=TICKS, observe=_look, trace=_look, stage_treatment=_as_built, stage_control=_fed_attacker, check_setup=check_setup)

    assert any(s.victim_hit_by == ATTACKER for s in result.treatment.trace), "the attacker did attack"
    assert _struck(result.treatment), f"the holder never struck: {result.treatment.trace[-1]}"
    assert not any(s.victim_hit_by == ATTACKER for s in result.control.trace) and not _struck(result.control), "it attacked nobody and is left alone"


def _told(victim: EntityState, source_id: Optional[int]) -> Stage:
    """The holder starts with one report of an attack on ``victim``, which stands beside the attacker."""
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        report = DangerReport(kind=DangerKind.ATTACK, affected_id=VICTIM, place=victim.navigation.position, first_tick=state.tick, last_tick=state.tick,
                              sense=DangerSense.HEARD if source_id is None else DangerSense.SEEN, source_id=source_id)
        holder = state.entities[HOLDER]
        memory = replace(holder.cognition.memory, dangers=(report,))
        holder = replace(holder, cognition=replace(holder.cognition, memory=memory))
        return replace(state, entities={**state.entities, HOLDER: holder, VICTIM: victim})
    return apply


SPIDER = _body(ATTACKER, 19.0, "spider", WOLF_PACK, "cave_spider", hp=45, max_hp=45, atk=12, def_stat=2)
SPIDER_VICTIM = replace(SPIDER, id=VICTIM, navigation=replace(SPIDER.navigation, position=(20.0, 0.0)))
STRONG_WOLF = _wolf(HOLDER, 25.0, hp=300, max_hp=300, atk=60, def_stat=15)
NOTHING_NAMED = "the report names nobody"
REPORTS = {
    NOTHING_NAMED: (_wolf(ATTACKER, 19.0), _guard(25.0), (_worker(TOWN), ATTACKER), (_worker(TOWN), None)),
    "the victim is a wolf and the guard is only at peace with wolves": (
        SPIDER, _guard(25.0, AT_PEACE_WITH_WOLVES), (_worker(AT_PEACE_WITH_WOLVES), ATTACKER), (_wolf(VICTIM, 20.0), ATTACKER)),
    "the victim is of another wild kind": (SPIDER, STRONG_WOLF, (_wolf(VICTIM, 20.0), ATTACKER), (SPIDER_VICTIM, ATTACKER)),
}


@pytest.mark.parametrize("attacker, holder, told, told_otherwise", REPORTS.values(), ids=REPORTS)
def test_a_body_leaves_the_attacker_alone_when_its_report_gives_no_reason(attacker, holder, told, told_otherwise):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        (report,) = state.entities[HOLDER].cognition.memory.dangers
        victim, source_id = told if arm == "treatment" else told_otherwise
        assert report.source_id == source_id and state.entities[VICTIM] == victim
        assert judge_power(state.entities[HOLDER], state.entities[ATTACKER], state).can_overcome and _look(state).gap > 1
        return True

    result = run_with_control(lambda: _world(attacker, told[0], holder), ticks=TICKS, observe=_look, trace=_look,
                              stage_treatment=_told(*told), stage_control=_told(*told_otherwise), check_setup=check_setup)

    assert _struck(result.treatment), f"the holder never struck: {result.treatment.trace[-1]}"
    assert not _struck(result.control)


def _weak(state: AuthoritativeState) -> AuthoritativeState:
    holder = state.entities[HOLDER]
    return replace(state, entities={**state.entities, HOLDER: replace(holder, combat=replace(holder.combat, atk=8, def_stat=0, hp=60, max_hp=60))})


def test_a_guard_that_cannot_win_never_strikes_the_wolf_it_has_a_reason_to_fight():
    """It still walks to the place it heard of, as before this rule; only the blow is under test."""
    bodies = _wolf(ATTACKER, 19.0, hp=200, max_hp=200, atk=25, def_stat=8, hunger=85.0), _worker(TOWN), _guard(28.0)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        judged = judge_power(state.entities[HOLDER], state.entities[ATTACKER], state)
        assert judged.can_overcome is (arm == "treatment") and (arm == "treatment" or judged.own_band < judged.perceived_band), "the control is weaker, not an equal"
        return _look(state).gap > 1

    result = run_with_control(lambda: _world(*bodies), ticks=TICKS, observe=_look, trace=_look, stage_treatment=_as_built, stage_control=_weak, check_setup=check_setup)

    assert _struck(result.treatment), f"the holder never struck: {result.treatment.trace[-1]}"
    assert any(s.victim_hit_by == ATTACKER for s in result.control.trace), "the reason is there in the control too"
    assert not _struck(result.control)


def test_a_body_that_cannot_win_leaves_a_wolf_that_hunts_it_as_it_would_without_the_reason():
    """The wolf hunts the holder itself. The control differs only in that the holder has no report, so it has no reason to fight."""
    wolf = _wolf(ATTACKER, 19.0, hp=200, max_hp=200, atk=25, def_stat=8, hunger=85.0)
    wolf = replace(wolf, inventory=replace(wolf.inventory, items=[ItemStack("iron_ore", FULL_LOAD)]))  # under a full load, so the holder is the quicker one
    worker = _worker(TOWN)
    far_victim = replace(worker, navigation=replace(worker.navigation, position=(80.0, 0.0)))
    holder = _body(HOLDER, 22.0, "human", TOWN, "village_worker", hp=60, max_hp=60, atk=8, def_stat=0)

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        body, attacker = state.entities[HOLDER], state.entities[ATTACKER]
        assert attacked_my_side(body, attacker, state.entities) is (arm == "treatment"), "the reason is there in the treatment only"
        judged = judge_power(body, attacker, state)
        return judged.own_band < judged.perceived_band

    def moves(state: AuthoritativeState) -> tuple:
        body, attacker = state.entities[HOLDER], state.entities[ATTACKER]
        return body.navigation.position, body.combat.hp, attacker.navigation.position, attacker.combat.last_attacker_id

    # One region with open ground to the east: a world without regions has no extent to flee in.
    open_ground = RegionState(id="open_ground", name="Open ground", bounds=(0, 0, 120, 20))

    result = run_with_control(lambda: replace(_world(wolf, far_victim, holder), regions={open_ground.id: open_ground}), ticks=25, observe=_look, trace=moves,
                              stage_treatment=_told(far_victim, ATTACKER), stage_control=_as_built, check_setup=check_setup)

    assert result.treatment.trace == result.control.trace
    assert all(struck_by is None for *_, struck_by in result.treatment.trace)
    assert result.treatment.observed.gap > 3, "it was hunted and got away"


def test_the_guard_strikes_an_orc_as_before():
    orc = _body(ATTACKER, 19.0, "orc", "orc_clan", "orc_brute", hp=150, max_hp=150, atk=18, def_stat=5)
    run = run_scenario(_world(orc, _worker(TOWN), _guard(28.0)), ticks=TICKS, observe=_look, trace=_look)
    assert any(s.victim_hit_by == ATTACKER for s in run.trace) and _struck(run)
