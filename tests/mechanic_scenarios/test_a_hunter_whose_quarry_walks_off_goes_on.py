"""A hunter which reaches its quarry strikes or goes on (ch02; tactical_contract, "Wakes of a fight").

The hunter starts beside its quarry in a fight it chose, still holding the pursuit step that brought it there, and the quarry holds a flight leg away from it. On the first tick the pursuit
ends, the quarry being in reach, and the quarry steps away. The quarry disengages evasively, so the step draws no free swing and no hit wakes it to turn back. The control switches off the one wake under test, and the same hunter stands until its brain turn.

A predator goes on after its quarry. A guard is asked only that it decides again: it lets a fleeing unhurt orc go, and whether guards should give chase is not decided here.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Iterator, Tuple

import pytest

from src.core.enums import ActionStyle
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, EntityState
from src.engine import scheduler
from tests.helpers.chosen_fight import choosing
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]


@pytest.fixture(scope="module", autouse=True)
def _swings_land_at_once():
    """The scene asks what wakes a hunter whose quarry has left its reach; a swing would only add the ticks it stands still for."""
    with one_tick_swings():
        yield


# The hunter's brain turn (id 1, cadence 10) is tick 9: long enough for the old rule to show its whole stand.
TICKS = 12
HUNTER, QUARRY = 1, 2
HUNTER_AT, QUARRY_AT, FLIGHT_TO = (21.0, 0.0), (20.0, 0.0), (2.0, 0.0)
FAR_TOWN = (81.0, 0.0)


def _body(body_id: int, pos: Tuple[float, float], kind: str, faction: str, archetype: str, *, hp: int, atk: int, hunger: float = 0.0) -> EntityState:
    body = make_entity(body_id, kind=kind, pos=pos, hp=hp, max_hp=hp, atk=atk, def_stat=5, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return replace(body, biological=replace(body.biological, hunger=hunger))


@dataclass(frozen=True)
class _Kind:
    hunter: EntityState
    quarry: EntityState


# A hunter's hunger of 65 is past the hunting line and below the one that weakens its blows.
CHASERS = {
    "a_wolf_after_a_person": _Kind(_body(HUNTER, HUNTER_AT, "wolf", "wild_beast_pack", "hungry_wolf", hp=300, atk=20, hunger=65.0),
                                   _body(QUARRY, QUARRY_AT, "human", "town_council", "village_worker", hp=600, atk=10)),
    "a_spider_after_a_plant_eater": _Kind(_body(HUNTER, HUNTER_AT, "spider", "wild_beast_pack", "cave_spider", hp=300, atk=20, hunger=65.0),
                                          _body(QUARRY, QUARRY_AT, "small_plant_eater", "wild_fauna", "wild_small_plant_eater", hp=600, atk=10)),
}
GUARD = _Kind(_body(HUNTER, HUNTER_AT, "human", "town_council", "frontier_guard", hp=300, atk=20),
              _body(QUARRY, QUARRY_AT, "orc", "orc_clan", "orc_brute", hp=600, atk=18))


def _pursuing(hunter: EntityState) -> EntityState:
    """The hunter, its chosen fight a few ticks old, holding STRIKE on the quarry and the pursuit step of the tactical pass toward it."""
    hunter = choosing(hunter, QUARRY)
    # A project created on the previous tick wakes the brain before the held move ends.
    project = replace(hunter.strategic.projects[hunter.strategic.current_project_id], created_tick=-10)
    hunter = replace(hunter, strategic=replace(hunter.strategic, projects={project.id: project}))
    navigation = replace(hunter.navigation, target=QUARRY_AT, movement_mode=MovementMode.PURSUE,
                         target_purpose=purpose_of(hunter, None, MovementMode.PURSUE), target_gated=True)
    task = replace(hunter.task, work_kind="ENTITY_MOVE", payload={"target_position": QUARRY_AT, "target_id": QUARRY},
                   held_intent=HeldIntent(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (QUARRY,)), 0))
    return replace(hunter, navigation=navigation, task=task)


def _fleeing(quarry: EntityState) -> EntityState:
    # Without the stored purpose the executor ends a held move on its first tick, before any step.
    navigation = replace(quarry.navigation, target=FLIGHT_TO, movement_mode=MovementMode.RETREAT,
                         target_purpose=purpose_of(quarry, None, MovementMode.RETREAT), target_gated=True)
    task = replace(quarry.task, work_kind="ENTITY_MOVE", payload={"target_position": FLIGHT_TO, "reason": "FLEE_THREAT"})
    return replace(quarry, navigation=navigation, task=task, combat=replace(quarry.combat, action_style=ActionStyle.EVASIVE))


def _world(kind: _Kind) -> AuthoritativeState:
    return make_state(entities=[_pursuing(kind.hunter), _fleeing(kind.quarry)], tick=1, seed=42, world_time=DAY_WORLD_TIME, town_center=FAR_TOWN)


def _row(state: AuthoritativeState) -> Tuple[bool, Tuple[float, float], Tuple[float, float]]:
    """(the hunter stands idle while its held strike's target lives, where the hunter is, where the quarry is)."""
    hunter, quarry = state.entities[HUNTER], state.entities[QUARRY]
    held = hunter.task.held_intent
    idle = (hunter.task.work_kind == "ENTITY_ACT" and not hunter.task.payload and quarry.combat.alive
            and held is not None and held.action is HeldAction.STRIKE and held.subject is not None and QUARRY in held.subject.ids)
    return idle, hunter.navigation.position, quarry.navigation.position


def _longest_stand(trace) -> int:
    longest = run = 0
    previous = HUNTER_AT
    for idle, at, _ in trace:
        run = run + 1 if idle and at == previous else 0
        previous = at
        longest = max(longest, run)
    return longest


def _ticks_holding_the_stale_strike(trace) -> int:
    """The ticks the hunter stands on its held strike before something decides again."""
    return next((tick for tick, (idle, _, _) in enumerate(trace) if not idle), len(trace))


@contextmanager
def _old_wake() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(scheduler, "just_left_swing_reach", lambda state, entity, target: False)
        yield


def _run(kind: _Kind):
    """Both arms of one row, each started at the end of its pursuit."""
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert state.entities[HUNTER].task.payload["target_id"] == QUARRY
        assert _row(state)[1:] == (HUNTER_AT, QUARRY_AT)
        return True

    result = run_with_control(lambda: _world(kind), ticks=TICKS, observe=_row, trace=_row, check_setup=check_setup,
                              stage_treatment=lambda s: s, control_rule_off=_old_wake)

    for arm in (result.treatment, result.control):
        idle, at, quarry_at = arm.trace[0]
        assert idle and at == HUNTER_AT and quarry_at != QUARRY_AT, f"the pursuit ends on reaching the quarry, which steps away: {arm.trace[0]}"
    return result


@pytest.mark.parametrize("kind", CHASERS.values(), ids=CHASERS)
def test_a_hunter_goes_on_when_the_quarry_it_reached_walks_off(kind):
    result = _run(kind)

    assert _longest_stand(result.treatment.trace) <= 2, result.treatment.trace
    assert result.treatment.trace[2][1] != HUNTER_AT, f"the hunter goes on after its quarry: {result.treatment.trace}"
    assert _longest_stand(result.control.trace) > 2, result.control.trace


def test_a_guard_decides_again_when_the_orc_it_reached_walks_off():
    result = _run(GUARD)

    assert _ticks_holding_the_stale_strike(result.treatment.trace) <= 2, result.treatment.trace
    assert _ticks_holding_the_stale_strike(result.control.trace) >= 8, result.control.trace
