"""A hero with nothing pressing and a guild hall in reach walks there and gets a membership record, through the real kernel
(TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE; TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES; ORG-05; divergence 2.280).

World: one compiled ``hero`` body of ``crowded_frontier`` (seed 42), alone, by day, needs zeroed and inventory empty. Setup only; nothing is forced per tick.
A hero short of its coin reserve values a paid quest above the join, so the scenes that claim "joins first" give it the reserve.
The quest visit (``ENABLE_GUILD_QUEST_GENERATION``) is run both ways because a kernel run has it ON by default and it competes for the same body.
The control is the same body in a world with no guild hall.
"""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content.blocker_settings import access_giveup_limit
from src.content.navigation_experience_settings import navigation_experience_settings
from src.core.quests import QuestState
from src.core.state import guild_memberships_of
from src.core.strategic import (
    REST_HERE_TARGET_ID,
    GoalKind,
    ObjectiveKind,
    ObjectiveState,
    ProjectState,
    ProjectStatus,
)
from src.engine.coin_reserve import coin_reserve
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from src.systems.strategic_systems import intelligence
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories

WORLD_ID = "crowded_frontier"
SEED = 42
HALL_KIND = "guild_hall"
MAX_TICKS = 400
AFTER_WORK_TICKS = 2400  # a day: room to finish or give up the quest and turn to the join
WALLED_TICKS = 800  # time to walk to the ring, give up on the hall and turn to the visit


class SetupError(Exception):
    """The scene did not reach the state the claim is about; never an AssertionError, so a strict xfail cannot hide it."""


def _setup(quest_visit: str, with_hall: bool = True, coin: int = 0):
    """The one-hero world and the body id; ``coin`` is what the body carries."""
    state = compile_world(WORLD_ID, SEED)
    body_id = min(i for i, e in state.entities.items() if e.identity.occupation == "hero" and e.combat.alive and e.navigation.lodged_in is None)
    body = state.entities[body_id]
    body = replace(body, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0))
    if HALL_KIND not in state.guilds:
        raise SetupError(f"{WORLD_ID} compiled no {HALL_KIND}")
    if not with_hall:
        state = replace(state, guilds={}, buildings={i: b for i, b in state.buildings.items() if b.kind != HALL_KIND})
    state = empty_inventories(replace(state, entities={body_id: body}))
    if coin:
        body = state.entities[body_id]
        state = replace(state, entities={body_id: replace(body, inventory=replace(body.inventory, gold=coin))})
    state = replace(state, world_time=DAY_WORLD_TIME, feature_flags={**(state.feature_flags or {}), "ENABLE_GUILD_QUEST_GENERATION": quest_visit})
    return state, body_id


def _kernel(state):
    return Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                  executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _tick_until(state, done, max_ticks):
    """Tick a kernel from ``state`` until ``done(state)`` holds; return (whether it held, the last state)."""
    kernel = _kernel(state)
    try:
        for _ in range(max_ticks):
            kernel.tick_once()
            if done(kernel._state):
                return True, kernel._state
        return False, kernel._state
    finally:
        kernel.shutdown()


def _projects(state, body_id, kind):
    """The body's stored projects of one goal kind, finished ones included."""
    return [p for p in state.entities[body_id].strategic.projects.values() if p.kind == kind]


def _current(state, body_id):
    """The body's current project while it is ACTIVE, else None."""
    strategic = state.entities[body_id].strategic
    project = strategic.projects.get(strategic.current_project_id or "")
    return project if project is not None and project.status == ProjectStatus.ACTIVE else None


def _visiting(state, body_id):
    project = _current(state, body_id)
    return project is not None and project.kind == GoalKind.GUILD


def _is_member(state, body_id):
    return bool(guild_memberships_of(state.guilds, body_id))


def _run(state, body_id):
    """Tick until the body holds a membership; return (joined, took a guild_join project, the quest-visit flag the kernel ran with, trail)."""
    kernel = _kernel(state)
    joined, took, trail = False, False, []
    ran_with = kernel._state.feature_flags.get("ENABLE_GUILD_QUEST_GENERATION")
    print(f"ENABLE_GUILD_QUEST_GENERATION in the kernel: {ran_with!r}")
    try:
        for tick in range(MAX_TICKS):
            kernel.tick_once()
            now = kernel._state
            strategic = now.entities[body_id].strategic
            took |= any(p.kind == GoalKind.GUILD_JOIN for p in strategic.projects.values())
            joined = _is_member(now, body_id)
            if tick % 25 == 0:
                trail.append((now.tick, now.entities[body_id].navigation.position, sorted((str(p.kind.value), p.status.value) for p in strategic.projects.values())))
            if joined:
                break
    finally:
        kernel.shutdown()
    return joined, took, ran_with, trail


@pytest.mark.slow
@pytest.mark.parametrize("quest_visit", ["OFF", "ON"])
def test_a_hero_with_a_hall_in_reach_takes_the_join_project_and_gets_a_record(quest_visit):
    joined, took, ran_with, trail = _run(*_setup(quest_visit))
    assert ran_with == quest_visit, f"setup: the kernel ran with {ran_with!r}, not {quest_visit!r}"
    assert took, f"no guild_join project was ever held: {trail}"
    assert joined, f"a guild_join project was held but no membership was recorded: {trail}"


@pytest.mark.slow
def test_control_the_same_hero_with_no_hall_takes_no_join_project():
    joined, took, _ran_with, _trail = _run(*_setup("ON", with_hall=False))
    assert not took and not joined


@pytest.mark.slow
def test_a_world_without_a_guild_still_has_the_quest_visit():
    state, body_id = _setup("ON", with_hall=False)
    visited, _ = _tick_until(state, lambda s: _visiting(s, body_id), MAX_TICKS)
    assert visited, "with no guild in the world the hero took no quest visit"


@pytest.mark.slow
def test_a_hero_joins_first_and_then_goes_on_visiting():
    state, body_id = _setup("ON", coin=coin_reserve())
    joined, state = _tick_until(state, lambda s: _is_member(s, body_id), MAX_TICKS)
    assert joined, "the hero never joined"
    assert not _projects(state, body_id, GoalKind.GUILD), "the hero took a quest visit before it joined"
    visited, _ = _tick_until(state, lambda s: _visiting(s, body_id), MAX_TICKS)
    assert visited, "the hero took no quest visit after it joined"


@pytest.mark.slow
def test_a_body_in_mid_visit_finishes_the_visit_and_then_joins():
    """The visit starts in the same world with its guild not yet founded; the guild is put back while the visit is under way."""
    state, body_id = _setup("ON")
    guilds = state.guilds
    visiting, state = _tick_until(replace(state, guilds={}), lambda s: _visiting(s, body_id), MAX_TICKS)
    assert visiting, "setup: the hero took no quest visit while the world had no guild"
    visit_id = _current(state, body_id).id

    def visit_over(now):
        assert not _is_member(now, body_id), "the hero joined while its visit was under way"
        return now.entities[body_id].strategic.projects[visit_id].status != ProjectStatus.ACTIVE

    ended, state = _tick_until(replace(state, guilds=guilds), visit_over, MAX_TICKS)
    assert ended, "the visit never ended"
    assert state.entities[body_id].strategic.projects[visit_id].status == ProjectStatus.COMPLETED, "the join displaced the visit"
    joined, _ = _tick_until(state, lambda s: _is_member(s, body_id), MAX_TICKS)
    assert joined, "the hero never joined after its visit ended"


def _quests(state, body_id):
    return [p for p in state.entities[body_id].strategic.projects.values() if isinstance(p, QuestState)]


@pytest.mark.slow
def test_a_hero_with_no_coin_takes_paid_work_first_and_joins_later():
    state, body_id = _setup("ON")
    took, state = _tick_until(state, lambda s: bool(_quests(s, body_id)), MAX_TICKS)
    assert took, "the hero took no quest"
    assert all(q.reward.gold > 0 for q in _quests(state, body_id)), "the quest it took pays no coin"
    assert not _is_member(state, body_id) and not _projects(state, body_id, GoalKind.GUILD_JOIN), "the hero turned to the join before it took work"
    joined, state = _tick_until(state, lambda s: _is_member(s, body_id), AFTER_WORK_TICKS)
    body = state.entities[body_id]
    assert joined, f"the hero never joined: gold {body.inventory.gold}, quests {[(q.quest_kind, q.quest_status, q.status) for q in _quests(state, body_id)]}"


def _walled_hall(state, body_id):
    """The same world with every tile around the guild hall blocked, so no body can stand within reach of it."""
    hall = next(b for b in state.buildings.values() if b.kind == HALL_KIND)
    x, y = int(hall.position[0]), int(hall.position[1])
    ring = {(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {(x, y)}
    bx, by = state.entities[body_id].navigation.position
    if (int(bx), int(by)) in ring or any((int(b.position[0]), int(b.position[1])) in ring for b in state.buildings.values()):
        raise SetupError(f"the ring around the hall at {(x, y)} covers the body or another building")
    return replace(state, blocked_tiles=set(state.blocked_tiles) | ring)


@pytest.mark.slow
def test_a_hero_whose_hall_cannot_be_reached_still_visits():
    try:
        state, body_id = _setup("ON", coin=coin_reserve())
        visited, state = _tick_until(_walled_hall(state, body_id), lambda s: _visiting(s, body_id), WALLED_TICKS)
    except AssertionError as error:  # from the world compiler or the kernel: not the claim below
        raise SetupError("an assertion failed before the claim was reached") from error
    if _is_member(state, body_id):
        raise SetupError("the hero joined through the wall")
    if not _projects(state, body_id, GoalKind.GUILD_JOIN):
        raise SetupError("the hero never took the join project")
    assert visited, "the hero never turned from the hall it cannot reach to the quest visit"


CLOSING_TICKS = 2000  # room for the four give-ups, the long window, and whatever the body is on when it ends (a night's sleep)


def _take_ups_and_closing(state, body_id, ticks):
    """(the ticks the join became the current project, the tick the hall's record first counted the limit of give-ups or None) over at most ``ticks`` kernel ticks; it stops at the first try after the window."""
    window = navigation_experience_settings().closed_place_ticks
    kernel = _kernel(state)
    held_before, times, closed_at = False, [], None
    try:
        for _ in range(ticks):
            kernel.tick_once()
            now = kernel._state
            project = _current(now, body_id)
            holds = project is not None and project.kind == GoalKind.GUILD_JOIN
            if holds and not held_before:
                times.append(now.tick)
            held_before = holds
            records = now.entities[body_id].cognition.memory.navigation.records
            if closed_at is None and any(r.purpose.project_kind == GoalKind.GUILD_JOIN.value and r.project_giveups >= access_giveup_limit() for r in records):
                closed_at = now.tick
            if closed_at is not None and times[-1] >= closed_at + window:
                break
    finally:
        kernel.shutdown()
    return times, closed_at


@pytest.mark.slow
def test_a_hall_given_up_on_four_times_is_left_for_the_long_window_and_then_tried_again():
    """The control, an open hall that is joined, is `test_a_hero_with_a_hall_in_reach_takes_the_join_project_and_gets_a_record`."""
    state, body_id = _setup("ON", coin=coin_reserve())
    times, closed_at = _take_ups_and_closing(_walled_hall(state, body_id), body_id, CLOSING_TICKS)
    print(f"join taken up at {times}; the hall counted {access_giveup_limit()} give-ups at tick {closed_at}")
    assert closed_at is not None, f"setup: the hall never counted {access_giveup_limit()} give-ups: {times}"
    end = closed_at + navigation_experience_settings().closed_place_ticks
    assert not [t for t in times if closed_at < t < end], f"the closed hall (from {closed_at} to {end}) was taken up: {times}"
    assert [t for t in times if t >= end], f"the hall was not tried again after its window ended at {end}: {times}"


def _record(project_id, kind, target, position, status):
    step = ObjectiveState(id=f"o_{project_id}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=position)
    return ProjectState(id=project_id, kind=kind, status=status, objectives=[step], active_objective_id=step.id, score=25.0,
                        suspended_since=0 if status == ProjectStatus.SUSPENDED else None)


def test_a_body_with_no_free_project_place_takes_its_next_goal_instead_of_the_join(monkeypatch):
    """TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN, under the general rule of
    TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE: the join is left out, and a tired body rests."""
    state, body_id = _setup("OFF")
    body = state.entities[body_id]
    here = body.navigation.position
    records = [_record("hurt", GoalKind.RECOVER, "8", here, ProjectStatus.SUSPENDED),
               _record("tired", GoalKind.FATIGUE, REST_HERE_TARGET_ID, here, ProjectStatus.SUSPENDED),
               _record("friends", GoalKind.SOCIAL, "9", here, ProjectStatus.SUSPENDED)]
    strategic = replace(body.strategic, projects={r.id: r for r in records}, current_project_id=None, current_objective_id=None,
                        profile=replace(body.strategic.profile, max_active_projects=3))
    body = replace(body, strategic=strategic, biological=replace(body.biological, sleep_debt=42.0))  # tired enough to pass the floor, below the join's own value
    left = set()
    traced = intelligence._trace_goal_choice
    monkeypatch.setattr(intelligence, "_trace_goal_choice", lambda *args: (left.update(score.kind for score in args[4].no_free_place), traced(*args)))

    rested, after = _tick_until(replace(state, entities={body_id: body}),
                                lambda s: s.entities[body_id].strategic.current_project_id == "tired", 40)

    assert rested
    assert GoalKind.GUILD_JOIN in left
    assert not _projects(after, body_id, GoalKind.GUILD_JOIN)
