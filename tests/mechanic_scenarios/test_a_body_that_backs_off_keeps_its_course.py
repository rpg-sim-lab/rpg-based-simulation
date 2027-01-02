"""A body that keeps its distance goes on minding the one that follows it (chapter 04, "One comparison"; divergence 2.344).

Real kernel, default flags, midday. A townsperson with an errand that lies west, past a stronger hungry wolf that hunts it, stands three tiles from that wolf. Its own
brain backs off east, the wolf falls more than four tiles behind and keeps coming. The body goes on keeping away; with the rule switched off it forgets the wolf and its
errand walks it back, straight past the wolf.
Pressing hunger still wins while the wolf follows, and a worn-out body collapses where it stands. Each need row runs two starting values of the same scene: at
the lower the body keeps away, at the higher it eats or collapses. A neutral body walking behind changes nothing.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import replace
from typing import NamedTuple, Optional

import pytest

from src.core.decision_bids import ThreatStanding
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import AuthoritativeState, EntityState, RegionState
from src.core.strategic import (
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ObjectiveStatus,
    ProjectState,
    ProjectStatus,
)
from src.engine.decision import danger_reading
from src.engine.decision.danger_reading import read_danger
from src.engine.observed_acts import THREAT_RANGE, closed_the_distance
from src.engine.sleep_debt import is_asleep
from src.engine.tile_distance import manhattan_tile_distance
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state, stack
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("mechanic_scenario")]

TICKS = 60
SUBJECT, FOLLOWER = 9, 1  # a body's turn comes when (tick + id) % 10 is 0: the subject decides at tick 1, before its errand can walk it anywhere
KINDS = ("human", "dwarf")
HOME = (20.0, 0.0)
GAP = 5
NEED_GAP = 6  # beyond the threat range with a tile to spare, and still in sight
NEAR_GAP = 3  # near enough to be a danger to a weaker body, not yet beside it
MEALS = 3
# A held keeping-away from a stronger body bids 60 or 65 (a near danger of 45 or 50, and the head start of 15). Food at hand is offered from hunger 40 and
# bids the hunger, so 45 loses and 90 wins. Sleep is no bid here: with a stronger enemy in view no rest in the open starts, so a tired body goes on until its
# debt reaches the collapse line (98) and it falls asleep where it stands. 97.9 crosses that line after the first turn.
LOW_NEED, HIGH_HUNGER, NEARLY_COLLAPSING = 45.0, 90.0, 97.9
LEG = 9  # a walk to keep away aims ten tiles off and ends within one of its point
GROUND = RegionState(id="open_ground", name="Open ground", bounds=(0, -10, 120, 10))  # without a region there is no tile to back off to


def _hunting_wolf(gap: int) -> EntityState:
    wolf = make_entity(FOLLOWER, kind="wolf", pos=(HOME[0] - gap, 0.0), hp=200, max_hp=200, atk=25, def_stat=8, readiness=100, attack_range=1,
                       properties={"faction_id": "wild_beast_pack", "archetype_id": "hungry_wolf"})
    return replace(wolf, biological=replace(wolf.biological, hunger=85.0))


def _wolf(gap: int = GAP) -> EntityState:
    wolf = _hunting_wolf(gap)
    navigation = replace(wolf.navigation, last_position=(HOME[0] - gap - 1, 0.0), last_moved_tick=1)  # it has just come a step closer
    return _errand(replace(wolf, navigation=navigation), (60.0, 0.0))  # its way lies past the body, so it keeps coming from behind


def _errand(body: EntityState, target: tuple[float, float]) -> EntityState:
    objective = ObjectiveState(id="o1", kind=ObjectiveKind.REACH_LOCATION, target=f"{target[0]},{target[1]}", target_position=target,
                               status=ObjectiveStatus.ACTIVE)
    project = ProjectState(id="p1", kind=GoalKind.CURIOSITY, status=ProjectStatus.ACTIVE, objectives=[objective], active_objective_id="o1", score=20.0)
    return replace(body, strategic=replace(body.strategic, projects={"p1": project}, current_project_id="p1", current_objective_id="o1"))


def _person(body_id: int, kind: str, pos: tuple[float, float], **extra) -> EntityState:
    return make_entity(body_id, kind=kind, pos=pos, hp=60, max_hp=60, atk=8, def_stat=0, readiness=100, attack_range=1,
                       properties={"faction_id": "town_council", "archetype_id": "village_worker"}, **extra)


def _keeping_away(body: EntityState) -> EntityState:
    held = HeldIntent(HeldAction.KEEP_AWAY, IntentSubject(SubjectKind.BODY, (FOLLOWER,)), 1)
    return replace(body, task=replace(body.task, held_intent=held))


def _world(*bodies: EntityState) -> AuthoritativeState:
    return make_state(entities=bodies, tick=1, seed=42, world_time=DAY_WORLD_TIME, regions={GROUND.id: GROUND})


def _row(state: AuthoritativeState) -> tuple:
    """(tick, the subject's position, the follower's position, the follower's last step, the subject's food units, what it holds)."""
    subject, other = state.entities[SUBJECT], state.entities[FOLLOWER]
    return (state.tick, subject.navigation.position, other.navigation.position,
            (other.navigation.last_position, other.navigation.last_moved_tick), sum(s.quantity for s in subject.inventory.items),
            None if subject.task.held_intent is None else subject.task.held_intent.action)


def _run(state: AuthoritativeState):
    return run_scenario(state, ticks=TICKS, observe=_row, trace=_row)


class _Turn(NamedTuple):
    """The state one tick leaves, which is what the next decision reads."""

    tick: int
    gap: int
    standing: Optional[ThreatStanding]  # how the subject reads the follower
    held: Optional[HeldAction]
    food: int
    asleep: bool
    eating: bool


def _turn(state: AuthoritativeState) -> _Turn:
    subject, other = state.entities[SUBJECT], state.entities[FOLLOWER]
    held = subject.task.held_intent
    return _Turn(state.tick, manhattan_tile_distance(subject.navigation.position, other.navigation.position),
                 next((t.standing for t in read_danger(subject, state).threats if t.body.id == FOLLOWER), None),
                 None if held is None else held.action, sum(s.quantity for s in subject.inventory.items), is_asleep(subject),
                 subject.action is not None and subject.action.action == "eat")


def _turns_of_a_followed_body(kind: str, **needs) -> list[_Turn]:
    """The initial state and every tick after it, for a body with an errand that already keeps away from the wolf coming behind it."""
    state = _world(_keeping_away(_errand(_person(SUBJECT, kind, HOME, **needs), (0.0, 0.0))), _wolf(NEED_GAP))
    run = run_scenario(state, ticks=TICKS, observe=_turn, trace=_turn)
    return [_turn(run.initial_state), *run.trace]


def _is_followed_from_afar(turn: _Turn) -> bool:
    """The wolf is a near threat from beyond the threat range, which for an unhurt body only the rule makes it."""
    return turn.held is HeldAction.KEEP_AWAY and turn.standing is ThreatStanding.NEAR and turn.gap > THREAT_RANGE


def _is_in_danger(turn: _Turn) -> bool:
    """It keeps away and the wolf is a danger to it, at whatever distance."""
    return turn.held is HeldAction.KEEP_AWAY and turn.standing in (ThreatStanding.NEAR, ThreatStanding.CLOSING)


def _steps_under_pursuit(run) -> list[tuple[int, int, int]]:
    """(tick, the gap before the subject's step, the gap to that same spot after it) for each tick, up to the wolf standing beside it, in which the
    follower's last recent step had come closer."""
    subject, other = run.initial_state.entities[SUBJECT], run.initial_state.entities[FOLLOWER]
    before, found = (run.initial_state.tick, subject.navigation.position, other.navigation.position), []
    last_step = (other.navigation.last_position, other.navigation.last_moved_tick)
    for tick, pos, follower, step, *_ in run.trace:
        gap = manhattan_tile_distance(before[1], before[2])
        if gap <= 1:
            break
        seen = replace(other, navigation=replace(other.navigation, position=before[2], last_position=last_step[0], last_moved_tick=last_step[1]))
        me = replace(subject, navigation=replace(subject.navigation, position=before[1]))
        if closed_the_distance(seen, me, before[0], within=math.inf):
            found.append((tick, gap, manhattan_tile_distance(pos, before[2])))
        before, last_step = (tick, pos, follower), step
    return found


def _walked_back(run) -> list[int]:
    """Ticks in which the subject's own step brought it nearer a follower that had lately come closer to it."""
    return [tick for tick, before, after in _steps_under_pursuit(run) if after < before]


@contextmanager
def _the_follower_is_forgotten():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(danger_reading, "_still_follows", lambda *a, **k: False)
        yield


def _trail(run) -> list:
    return [(tick, pos, other) for tick, pos, other, *_ in run.trace]


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_keeping_away_does_not_walk_back_towards_the_wolf_that_follows(kind):
    state = _world(_errand(_person(SUBJECT, kind, HOME), (0.0, 0.0)), _hunting_wolf(NEAR_GAP))
    subject = state.entities[SUBJECT]
    threats = read_danger(subject, state).threats
    assert [t.body.id for t in threats] == [FOLLOWER] and threats[0].band_gap < 0, "perceived and stronger"
    assert subject.task.held_intent is None, "backing off is its own brain's choice"
    kept = _run(state)
    assert any(held is HeldAction.KEEP_AWAY for *_, held in kept.trace), ("it kept away", _trail(kept))
    assert max(pos[0] for _, pos, *_ in kept.trace) >= HOME[0] + LEG, ("it reached its spot", _trail(kept))
    assert any(gap > THREAT_RANGE for _, gap, _ in _steps_under_pursuit(kept)), ("the wolf still came from beyond the threat range", _trail(kept))
    assert not _walked_back(kept), (_walked_back(kept), _trail(kept))
    with _the_follower_is_forgotten():
        rule_off = _run(state)
    assert _walked_back(rule_off), ("with the rule off it walks back, so the arm above can fail", _trail(rule_off))


@pytest.mark.parametrize("kind", KINDS)
def test_a_followed_body_eats_only_when_its_hunger_presses(kind):
    hungry = _turns_of_a_followed_body(kind, hunger=HIGH_HUNGER, items=[stack("travel_ration", MEALS)])
    peckish = _turns_of_a_followed_body(kind, hunger=LOW_NEED, items=[stack("travel_ration", MEALS)])
    meal = next((i for i, turn in enumerate(hungry) if turn.held is HeldAction.EAT_HERE), None)
    assert meal, ("it never chose to eat", hungry)
    assert _is_followed_from_afar(hungry[meal - 1]), ("it chose the meal while the wolf followed", hungry[: meal + 1])
    # the wolf comes on before the meal's last tick, so the meal is begun and left. A hunger that does not press chooses no meal in danger; out of it, it may eat
    assert any(turn.eating for turn in hungry), ("it never began a meal", hungry)
    chosen_in_danger = [turn for before, turn in zip(peckish, peckish[1:])
                        if turn.held is HeldAction.EAT_HERE and before.held is not HeldAction.EAT_HERE and before.standing is not None]
    assert not chosen_in_danger, ("a hunger that does not press chose a meal in danger", chosen_in_danger, peckish)
    assert _is_followed_from_afar(peckish[meal - 1]), ("the same turn, the same danger", peckish[: meal + 1])
    assert peckish[meal].held is HeldAction.KEEP_AWAY and peckish[meal].food == MEALS, ("a hunger that does not press waits", peckish[: meal + 1])


@pytest.mark.parametrize("kind", KINDS)
def test_a_followed_body_sleeps_only_when_it_collapses(kind):
    exhausted = _turns_of_a_followed_body(kind, sleep_debt=NEARLY_COLLAPSING)
    tired = _turns_of_a_followed_body(kind, sleep_debt=LOW_NEED)
    rest = next((i for i, turn in enumerate(exhausted) if turn.asleep), None)
    assert rest, ("it never collapsed", exhausted)
    assert _is_in_danger(exhausted[rest - 1]), ("it collapsed while the wolf followed", exhausted[: rest + 1])
    assert _is_in_danger(tired[rest - 1]), ("the same turn, in danger too", tired[: rest + 1])
    assert tired[rest].held is HeldAction.KEEP_AWAY and not tired[rest].asleep, ("a smaller debt waits", tired[: rest + 1])


@pytest.mark.parametrize("kind", KINDS)
def test_a_neutral_body_walking_behind_changes_nothing(kind):
    subject = _errand(_person(SUBJECT, kind, HOME), (40.0, 0.0))
    behind = _errand(_person(FOLLOWER, "human" if kind == "dwarf" else "dwarf", (HOME[0] - GAP, 0.0)), (40.0, 0.0))
    state = _world(subject, behind)
    assert read_danger(state.entities[SUBJECT], state).threats == (), "it is on no threat list"
    kept = _run(state)
    with _the_follower_is_forgotten():
        rule_off = _run(state)
    assert max(other[0] for _, _, other, *_ in kept.trace) > HOME[0] - GAP, "it walked behind"
    assert all(held is not HeldAction.KEEP_AWAY for *_, held in kept.trace), ("it was never kept away from", _trail(kept))
    assert kept.trace == rule_off.trace
