"""Real kernel, default flags: with no project place free, a goal that would need one is left out before the choice.

TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE. A person and a wolf hold three live records and see a foe: taking the foe
on is the best goal and has no record. A weaker goal with a suspended record is taken only over the current project's normal margin, an
escalated need is still let in, and the pass keeps its lead cleanup."""
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.core.strategic import (
    GoalKind,
    LeadKind,
    LeadState,
    ObjectiveKind,
    ObjectiveState,
    ProjectState,
    ProjectStatus,
)
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.policy import GovernorPolicy, RuntimeMode
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor

SEED = 42
KINDS = [("human", Faction.HERO_GUILD, Faction.MONSTER_HORDE), ("wolf", Faction.MONSTER_HORDE, Faction.HERO_GUILD)]


def _record(project_id, kind, target, position, status=ProjectStatus.SUSPENDED):
    step = ObjectiveState(id=f"o_{project_id}", kind=ObjectiveKind.REACH_LOCATION, target=target, target_position=position)
    return ProjectState(id=project_id, kind=kind, status=status, objectives=[step], active_objective_id=step.id, score=25.0,
                        suspended_since=1 if status == ProjectStatus.SUSPENDED else None)


def _full_body(kind, faction, *, hunger, sleep_debt, records, current):
    body = (V2EntityBuilder(1).kind(kind).location(10.0, 10.0).combat(hp=100, max_hp=100).identity(faction=faction)
            .cognition(max_active_projects=3).lifecycle(active=True).build())
    lead = LeadState(id="lead_tried", kind=LeadKind.LOCATION, subject="(30.0, 30.0)", tested=True, test_outcome="FAILURE")
    strategic = replace(body.strategic, projects={r.id: r for r in records}, current_project_id=current, current_objective_id=f"o_{current}",
                        leads={lead.id: lead})
    return replace(body, strategic=strategic, biological=replace(body.biological, hunger=hunger, sleep_debt=sleep_debt))


def _one_cadence(body, foe_faction):
    foe = (V2EntityBuilder(2).kind("deer").location(10.0, 13.0).combat(hp=15, max_hp=15, atk=1).identity(faction=foe_faction)
           .lifecycle(active=True).build())
    state = AuthoritativeState(entities={1: body, 2: foe}, tick=1, seed=SEED, world_time=DAY_WORLD_TIME, town_center=(2.0, 10.0))
    # The strategic pass runs at the NORMAL cadence whatever the host's speed: a slow tick would else make the governor skip it.
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    try:
        for _ in range(GovernorPolicy.from_mode(RuntimeMode.NORMAL).system_cadence.strategic_intelligence):
            object.__setattr__(kernel._state, "entities", {1: kernel._state.entities[1], 2: foe})  # the foe stands still and does nothing
            kernel.tick_once()
        return kernel._state.entities[1].strategic
    finally:
        kernel.shutdown()


def _held(current_kind):
    return [_record("now", current_kind, "7", (30.0, 10.0), ProjectStatus.ACTIVE), _record("tired", GoalKind.FATIGUE, "rest_here", (10.0, 10.0)),
            _record("friends", GoalKind.SOCIAL, "8", (20.0, 20.0))]


@pytest.mark.parametrize("kind,faction,foe", KINDS)
def test_the_weaker_goal_resumes_only_over_the_margin(kind, faction, foe):
    strategic = _one_cadence(_full_body(kind, faction, hunger=0.0, sleep_debt=45.0, records=_held(GoalKind.CURIOSITY), current="now"), foe)

    assert strategic.current_project_id == "tired"
    assert strategic.projects["now"].status == ProjectStatus.SUSPENDED
    assert set(strategic.projects) == {"now", "tired", "friends"}  # nothing added, evicted or trimmed
    assert sum(p.status in (ProjectStatus.ACTIVE, ProjectStatus.SUSPENDED) for p in strategic.projects.values()) == 3


@pytest.mark.parametrize("kind,faction,foe", KINDS)
def test_the_weaker_goal_under_the_margin_leaves_the_current_project_and_the_lead_is_cleaned_up(kind, faction, foe):
    strategic = _one_cadence(_full_body(kind, faction, hunger=35.0, sleep_debt=36.0, records=_held(GoalKind.HUNGER), current="now"), foe)

    assert strategic.current_project_id == "now"
    assert strategic.projects["tired"].status == ProjectStatus.SUSPENDED
    assert set(strategic.projects) == {"now", "tired", "friends"}
    assert strategic.leads["lead_tried"].failure_count == 1


@pytest.mark.parametrize("kind,faction,foe", KINDS)
def test_an_escalated_need_is_let_in_at_full_places(kind, faction, foe):
    records = [_record("now", GoalKind.SOCIAL, "7", (30.0, 10.0), ProjectStatus.ACTIVE), _record("hurt", GoalKind.RECOVER, "9", (10.0, 10.0)),
               _record("look", GoalKind.CURIOSITY, "8", (20.0, 20.0))]
    strategic = _one_cadence(_full_body(kind, faction, hunger=0.0, sleep_debt=90.0, records=records, current="now"), foe)

    assert strategic.projects[strategic.current_project_id].kind == GoalKind.FATIGUE
    assert len(strategic.projects) == 4
