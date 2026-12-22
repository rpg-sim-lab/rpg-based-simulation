"""A hero with nothing pressing and a guild hall in reach walks there and gets a membership record, through the real kernel
(TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE; ORG-05; divergence 2.280).

World: one compiled ``hero`` body of ``crowded_frontier`` (seed 42), alone, by day, needs zeroed and inventory empty. Setup only; nothing is forced per tick.
The quest visit (``ENABLE_GUILD_QUEST_GENERATION``) is run both ways because a kernel run has it ON by default and it competes for the same body.
The control is the same body in a world with no guild hall.
"""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.state import guild_memberships_of
from src.core.strategic import GoalKind
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world, empty_inventories

WORLD_ID = "crowded_frontier"
SEED = 42
HALL_KIND = "guild_hall"
MAX_TICKS = 400


def _setup(quest_visit: str, with_hall: bool = True):
    """The one-hero world and the body id."""
    state = compile_world(WORLD_ID, SEED)
    body_id = min(i for i, e in state.entities.items() if e.identity.occupation == "hero" and e.combat.alive and e.navigation.lodged_in is None)
    body = state.entities[body_id]
    body = replace(body, biological=replace(body.biological, hunger=0.0, sleep_debt=0.0, rest_pressure=0.0))
    assert HALL_KIND in state.guilds, f"{WORLD_ID} compiled no {HALL_KIND}"
    if not with_hall:
        state = replace(state, guilds={}, buildings={i: b for i, b in state.buildings.items() if b.kind != HALL_KIND})
    state = empty_inventories(replace(state, entities={body_id: body}))
    state = replace(state, world_time=DAY_WORLD_TIME, feature_flags={**(state.feature_flags or {}), "ENABLE_GUILD_QUEST_GENERATION": quest_visit})
    return state, body_id


def _run(state, body_id):
    """Tick until the body holds a membership; return (joined, took a guild_join project, the quest-visit flag the kernel ran with, trail)."""
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    joined, took, trail = False, False, []
    ran_with = kernel._state.feature_flags.get("ENABLE_GUILD_QUEST_GENERATION")
    print(f"ENABLE_GUILD_QUEST_GENERATION in the kernel: {ran_with!r}")
    try:
        for tick in range(MAX_TICKS):
            kernel.tick_once()
            now = kernel._state
            strategic = now.entities[body_id].strategic
            took |= any(p.kind == GoalKind.GUILD_JOIN for p in strategic.projects.values())
            joined = bool(guild_memberships_of(now.guilds, body_id))
            if tick % 25 == 0:
                trail.append((now.tick, now.entities[body_id].navigation.position, sorted((str(p.kind.value), p.status.value) for p in strategic.projects.values())))
            if joined:
                break
    finally:
        kernel.shutdown()
    return joined, took, ran_with, trail


@pytest.mark.slow
@pytest.mark.parametrize("quest_visit", [
    "OFF",
    pytest.param("ON", marks=pytest.mark.xfail(strict=True, reason="TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE: with the quest visit on (the kernel default) no join project is ever held")),
])
def test_a_hero_with_a_hall_in_reach_takes_the_join_project_and_gets_a_record(quest_visit):
    joined, took, ran_with, trail = _run(*_setup(quest_visit))
    assert ran_with == quest_visit, f"setup: the kernel ran with {ran_with!r}, not {quest_visit!r}"
    assert took, f"no guild_join project was ever held: {trail}"
    assert joined, f"a guild_join project was held but no membership was recorded: {trail}"


@pytest.mark.slow
def test_control_the_same_hero_with_no_hall_takes_no_join_project():
    joined, took, _ran_with, _trail = _run(*_setup("ON", with_hall=False))
    assert not took and not joined
