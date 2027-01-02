"""A body answering the first of several cries holds that one answer until it becomes a fight with a hostile it sees, also when its report list overflows (Bible ch04 section 14).

Seven people stand in a wide arc at night, each beside a bandit; the first is nearest and dies of the first blow, so its cry is never refreshed and becomes the oldest
report. At night the cries carry further than sight, so the answer is a walk toward a heard place. Two archetypes stand in the holder's place, a guard and a guild
hero, each answering its own faction: every archetype that declares a `defend_weight` is human, so no second species can answer. Nothing is ordered.
The nearest bandit has chosen its fight, so its victim is struck first; the others open theirs on their own turns.
Real kernel, default flags, seed 42. The control is the same scene with two cries, so that the list holds every report.
"""
from __future__ import annotations

import dataclasses
from typing import Callable, Optional, Tuple

import pytest

from src.config.profiles import PROD_SMALL
from src.content.danger_settings import danger_settings
from src.core.danger_report_objective import is_report_objective, report_target_id
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import ObjectiveKind
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import ConcurrentExecutionAdapter, LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.perceived_neighbours import perceived_hostiles
from src.engine.worker_manager import WorkerManager
from src.platform.rng import DeterministicRNG
from tests.helpers.chosen_fight import choosing
from tests.helpers.entities import make_entity, make_state
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import Arm, ControlledRun, run_with_control

pytestmark = [pytest.mark.domain("cognition"), pytest.mark.level("scenario")]

# 24 ticks: the raid's blows land at the end of their swings, so the answer becomes a fight later.
SEED, TICKS, HOLDER, FIRST = 42, 24, 1, 10
PLACES = ((11, 0), (11, 4), (11, -4), (8, 7), (8, -7), (4, 11), (4, -11))
FEW = 2
HOLDERS = {"frontier_guard": "town_council", "adventurer_hero": "hero_guild"}
PROFILE = PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9})  # a loaded host must not change what the bodies do


def _body(i: int, faction: str, archetype: str, pos: Tuple[int, int], hp: int, max_hp: int, atk: int, def_stat: int, readiness: int) -> EntityState:
    return make_entity(i, kind="human", pos=(float(pos[0]), float(pos[1])), hp=hp, max_hp=max_hp, atk=atk, def_stat=def_stat, readiness=readiness, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _night_raid(archetype: str) -> AuthoritativeState:
    faction = HOLDERS[archetype]
    bodies = [_body(HOLDER, faction, archetype, (0, 0), 120, 120, 12, 4, 100)]
    for k, (x, y) in enumerate(PLACES):
        first = k == 0
        bodies.append(_body(FIRST + k, faction, "village_worker", (x, y), 5 if first else 100, 100, 1, 0, 0))
        bandit = _body(FIRST + 10 + k, "bandit_company", "bandit_cutpurse", (x + 1, y), 70, 70, 10, 2, 100 if first else 70)
        bodies.append(choosing(bandit, FIRST) if first else bandit)
    return make_state(entities=bodies, tick=1, seed=SEED, world_time=0)


def _few_cries(state: AuthoritativeState) -> AuthoritativeState:
    gone = {i for k in range(FEW, len(PLACES)) for i in (FIRST + k, FIRST + 10 + k)}
    return dataclasses.replace(state, entities={i: e for i, e in state.entities.items() if i not in gone}, town_entity_ids=set(state.town_entity_ids) - gone)


def _seen(state: AuthoritativeState) -> Tuple[Optional[str], Tuple[int, ...], Tuple[str, ...], Optional[str], Optional[int]]:
    """(the report target the holder is answering or None, the victims its reports are about, the targets of its reports about the first victim,
    the current project's id, the living hostile the holder sees and has a DEFEAT_ENEMY step on or None)."""
    holder = state.entities[HOLDER]
    project = holder.strategic.projects.get(holder.strategic.current_project_id or "")
    step = None if project is None else next((o for o in project.objectives if o.id == project.active_objective_id), None)
    answering = step.target if step is not None and is_report_objective(project, step) else None
    dangers = holder.cognition.memory.dangers
    fought = None
    if step is not None and step.kind == ObjectiveKind.DEFEAT_ENEMY and step.target_entity_id in {h.id for h in perceived_hostiles(holder, state)}:
        fought = step.target_entity_id  # the hostile list holds living bodies only
    return (answering, tuple(r.affected_id for r in dangers), tuple(report_target_id(r) for r in dangers if r.affected_id == FIRST),
            holder.strategic.current_project_id, fought)


def _check_setup(state: AuthoritativeState, arm: Arm) -> bool:
    holder = state.entities[HOLDER]
    assert holder.combat.alive and holder.navigation.position == (0.0, 0.0), "the holder"
    first = state.entities[FIRST]
    assert first.combat.alive and first.combat.hp == 5, "the first victim"
    victims = [i for i in range(FIRST, FIRST + len(PLACES)) if i in state.entities]
    assert len(victims) == (len(PLACES) if arm == "treatment" else FEW), "the number of cries"
    for i in victims:
        x, y = state.entities[i].navigation.position
        assert state.entities[i + 10].navigation.position == (x + 1.0, y), "each victim has its bandit one tile away"
    return True


@pytest.fixture(scope="module", params=HOLDERS)
def runs(request: pytest.FixtureRequest) -> ControlledRun:
    return run_with_control(lambda: _night_raid(request.param), ticks=TICKS, observe=lambda s: None, trace=_seen, profile=PROFILE,
                            stage_treatment=lambda s: s, stage_control=_few_cries, check_setup=_check_setup)


def _answers_from_the_first(trace: Tuple) -> Tuple:
    start = next(i for i, (answering, *_) in enumerate(trace) if answering is not None)
    assert trace[start][0] in trace[start][2]  # the answer is to the first victim's cry
    return trace[start:]


def _assert_one_answer_until_a_fight(after: Tuple) -> None:
    end = next((i for i, (answering, *_) in enumerate(after) if answering is None), None)
    assert end is not None, "the answer never became a fight"
    held = after[:end]
    assert len({(answering, project) for answering, _, _, project, _ in held}) == 1  # one answer, one project, while it is held
    assert all(answering in first_reports for answering, _, first_reports, _, _ in held)  # and its report is held throughout
    *_, project, fought = after[end]
    assert project == held[0][3] and fought is not None  # it ends as a fight with a hostile the body sees, in the same project
    assert all(answering is None for answering, *_ in after[end:])  # and no second answer is started


def test_the_first_cry_is_still_answered_after_the_list_overflows(runs: ControlledRun) -> None:
    after = _answers_from_the_first(runs.treatment.trace)
    heard = {victim for _, victims, *_ in runs.treatment.trace for victim in victims}
    assert len(heard) > danger_settings().danger_reports_max >= len(after[-1][1])  # the list really overflowed
    _assert_one_answer_until_a_fight(after)


def test_control_with_few_cries_the_answer_is_the_same_and_nothing_is_evicted(runs: ControlledRun) -> None:
    """Two cries plus two reports about bandits the villagers hit back fill the list of 4, and a full list that holds every report heard has evicted none."""
    after = _answers_from_the_first(runs.control.trace)
    heard = {victim for _, victims, *_ in runs.control.trace for victim in victims}
    assert 1 < len(heard) <= danger_settings().danger_reports_max and set(after[-1][1]) == heard
    _assert_one_answer_until_a_fight(after)
    assert after[0][0] == _answers_from_the_first(runs.treatment.trace)[0][0]


def _by_day(state: AuthoritativeState) -> AuthoritativeState:
    """The raid at noon with the holder close enough to see attackers and pick its target among them."""
    holder = state.entities[HOLDER]
    near = dataclasses.replace(holder, navigation=dataclasses.replace(holder.navigation, position=(6.0, 0.0)))
    return dataclasses.replace(state, entities={**state.entities, HOLDER: near}, world_time=1200)


def _by_night(state: AuthoritativeState) -> AuthoritativeState:
    return state


def _hashes(state: AuthoritativeState, executor: object) -> Tuple[list, bool]:
    """(the state hash after every tick, whether the holder held a report in the run)."""
    kernel = Kernel(profile=PROFILE, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                    executor=executor, governor=PinnedNormalGovernor())
    hashes, held = [], False
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel._state))
            held |= bool(_seen(kernel._state)[1])
    finally:
        kernel.shutdown()
    return hashes, held


@pytest.mark.parametrize("stage", [_by_night, _by_day])
def test_the_worker_route_gives_the_same_state_on_every_tick_with_reports_held(stage: Callable[[AuthoritativeState], AuthoritativeState]) -> None:
    workers = WorkerManager(max_workers=2, use_processes=False)
    try:
        concurrent, _ = _hashes(stage(_night_raid("frontier_guard")), ConcurrentExecutionAdapter(workers))
    finally:
        workers.shutdown()
    sequential, held = _hashes(stage(_night_raid("frontier_guard")), LocalSequentialExecutor())
    assert held
    assert concurrent == sequential
