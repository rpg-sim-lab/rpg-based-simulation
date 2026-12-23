"""Characterization tests for EventExtractor.extract (TCK-20261028-EVENT-EXTRACTOR-CHARACTERIZATION-TESTS).

These pin what ``extract`` emits today, so that moving its code (TCK-20261028-EVENT-EXTRACTOR-SPLIT-BY-DOMAIN) can be shown to change nothing.
They are not a statement that the pinned behavior is right.

Configs: default flags, each of the 4 ``ENABLE_PUSH_EVENT_SHAPERS*`` rollback flags off alone, all four off under LIGHT and under NORMAL.
For every ``extract`` call a row holds, per config, the number of events and a SHA-256 prefix over the ordered canonical lines. A canonical line is one
event as sorted-key JSON with ``timestamp``, ``created_at`` and ``event_id`` left out (wall clock / random). Emission order is part of the digest.

Two sources of calls:
- the corpus: every ``extract`` call made by the existing ``test_event_extractor_*.py`` unit tests, recorded by a pytest plugin
  (extractor_characterization/recorder_plugin.py) and compared with a committed fixture,
  tests/fixtures/event_extractor_characterization/unit_corpus.jsonl. Pinned rows must match exactly; a new unit test adds rows without a failure.
- two seeded real-Kernel runs under ``audit_mode`` (extractor_characterization/kernel_scenario.py), run live, with no committed rows
  (TCK-20261223-THE-KERNEL-RUNS-FIXTURE-IS-REPLACED-BY-LIVE-CHECKS). They check that a run finishes, that two hash seeds give the same rows,
  that the configs with real content still emit, and that the built-in flags equal the default flags.

So a change of event output that shows only in real runs is NOT caught here. A refactor of the extractor compares the real runs by hand: at base
and at head, for both worlds, with ``PYTHONHASHSEED=0`` and the four rollback flags unset, run
    python -m tests.unit.observability.extractor_characterization.kernel_scenario <world> 42 200
and diff the outputs. A differing row names the tick and the config, not the event. For the unit corpus only, ``EXTRACTOR_RECORD_FULL=<path>``
records full event lines (the pytest plugin in recorder_plugin.py reads it; the kernel scenario does not).

Hash seed: set-listing events used to follow the process hash seed; the emit-order fix (#790) sorts them.

Modes: ``OFF`` returns ``[]``. LIGHT and LONG_RUN are treated alike and any other mode differently, in the four mode checks inside the
rollback branches; ``all_off_light`` vs ``all_off_normal`` pin both sides.

Regenerating the corpus fixture (only for an intentional change of extract()'s output, agreed with rpg-planner first):
    python -m tests.unit.observability.extractor_characterization.corpus
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from src.core.state import AuthoritativeState, EntityState
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate
from src.observability.config import ObservabilityMode
from src.observability.divergence_episode import DivergenceEpisodes
from src.observability.event_extractor import EventExtractor
from tests.helpers.entities import make_entity, make_state
from tests.unit.observability import test_event_extractor_cognition as cognition
from tests.unit.observability import test_event_extractor_progression as progression
from tests.unit.observability.extractor_characterization import corpus
from tests.unit.observability.extractor_characterization.recorder_plugin import (
    _STATE_NAMES,
    CONFIGS,
    FLAGS,
)


def test_off_mode_emits_nothing():
    assert EventExtractor.extract(object(), object(), None, ObservabilityMode.OFF) == []


def test_config_matrix_covers_every_rollback_flag_and_both_mode_sides():
    names = set(CONFIGS)
    assert {f"off_{flag}" for flag in FLAGS} <= names
    assert {"as_built", "default_flags", "all_off_light", "all_off_normal"} <= names
    assert len(FLAGS) == 4


def test_reset_run_state_clears_all_eight_collections_and_divergence_episodes():
    try:
        EventExtractor._seen_routing_families[1] = {"f"}
        EventExtractor._last_xp_tick[1] = 5
        EventExtractor._emitted_plateau.add(1)
        EventExtractor._emitted_stale_leads[1] = {"lead"}
        EventExtractor._emitted_social_memory.add((1, 2))
        EventExtractor._emitted_contract_milestones.add("c:25%")
        EventExtractor._last_capability_growth_tick[1] = 7
        EventExtractor._emitted_capability_stalled.add(1)
        DivergenceEpisodes._diverged.add(1)
        DivergenceEpisodes._against_danger.add(1)
        assert len(_STATE_NAMES) == 8
        EventExtractor.reset_run_state()
        for name in _STATE_NAMES:
            assert not getattr(EventExtractor, name), name
        assert not DivergenceEpisodes._diverged
        assert not DivergenceEpisodes._against_danger
    finally:
        EventExtractor.reset_run_state()


def test_unit_corpus_matches_pinned_fixture():
    expected = corpus.load_rows(corpus.CORPUS_FIXTURE)
    assert expected, "unit corpus fixture is empty"
    problems = corpus.differences(expected, corpus.run_corpus())
    assert not problems, f"{len(problems)} pinned extract() outputs moved; first: {problems[:5]}"


def test_emit_once_events_are_pinned_across_ticks_in_the_corpus():
    # The emit-once events (plateau, stale lead, social memory, capability stalled) are pinned by the multi-call
    # tests that already exercise them; the contract-milestone dedupe happens inside one call, so its digest pins it: after the call that emits, the calls with the same trigger must stay at 0 events, and the digest of that call is in the fixture.
    rows = corpus.load_rows(corpus.CORPUS_FIXTURE)
    by_test: dict[str, list[dict]] = {}
    for row in rows:
        by_test.setdefault(row["test"], []).append(row)
    names = (
        "test_event_extractor_progression.py::TestProgressionPlateauDetected::test_fires_only_once_per_entity_per_run",
        "test_event_extractor_progression.py::TestCapabilityGrowthStalled::test_fires_only_once_per_entity_per_run",
        "test_event_extractor_information2.py::TestBeliefStale::test_fires_only_once_per_lead_per_run",
        "test_event_extractor_social_memory.py::test_once_per_run_no_duplicate",
    )
    for suffix in names:
        calls = [r for t, rs in by_test.items() if t.endswith(suffix) for r in rs]
        assert len(calls) >= 2, f"{suffix} must make 2+ extract calls, saw {len(calls)}"
        counts = [r["results"]["as_built"][0] for r in sorted(calls, key=lambda r: r["call"])]
        first = next((i for i, n in enumerate(counts) if n), None)
        assert first is not None, f"{suffix}: never emitted, got {counts}"
        assert counts[-1] == 0 and not any(counts[first + 1:]), f"{suffix}: expected an emission, then silence, got {counts}"


def test_corpus_recording_is_identical_under_a_second_hash_seed():
    """Emit order no longer follows the process hash seed (emit-order fix), so a recording at another seed must equal the one pinned at seed 0, row for row."""
    assert corpus.run_corpus(corpus.ALT_HASH_SEED) == corpus.load_rows(corpus.CORPUS_FIXTURE)


# -- the two live kernel runs --

KernelRun = tuple[tuple[str, int, int], list[dict[str, Any]]]  # ((world, seed, ticks), rows at the pinned hash seed)

# Rollback-path and both-modes configs: the ones that emit on most ticks of a real run. The others emit a handful of events in 200 ticks, so no count is asserted for them.
_CONFIGS_WITH_CONTENT = ("all_off_normal", "all_off_light", "off_ENABLE_PUSH_EVENT_SHAPERS_PHASE2")
_MIN_EMITTING_TICKS = 50


# The two runs are separate fixtures, and each world is one xdist group so that its tests share a worker and the fixtures: no single test then
# pays for both runs inside the per-test time limit (tests/conftest.py), which covers fixture setup too.
_KERNEL_PARAMS = [pytest.param(s, id=s[0], marks=pytest.mark.xdist_group(f"kernel_run_{s[0]}")) for s in corpus.KERNEL_SCENARIOS]


@pytest.fixture(scope="module", params=_KERNEL_PARAMS)
def kernel_run(request: pytest.FixtureRequest) -> KernelRun:
    """One world run at the pinned hash seed. A run that does not finish fails here."""
    return request.param, corpus.run_kernel_scenario(*request.param)


@pytest.fixture(scope="module")
def other_seed_rows(kernel_run: KernelRun) -> list[dict[str, Any]]:
    """The same world run again at the other hash seed."""
    return corpus.run_kernel_scenario(*kernel_run[0], corpus.ALT_HASH_SEED)


def test_kernel_run_covers_every_tick_in_light_mode(kernel_run: KernelRun) -> None:
    """One row per tick, all in LIGHT mode."""
    (_, _, ticks), rows = kernel_run
    assert len(rows) == ticks
    assert {r["mode"] for r in rows} == {ObservabilityMode.LIGHT.value}


def test_kernel_run_is_the_same_under_a_second_hash_seed(kernel_run: KernelRun, other_seed_rows: list[dict[str, Any]]) -> None:
    """The same rows at both hash seeds."""
    assert other_seed_rows == kernel_run[1]


def test_kernel_run_configs_with_real_content_still_emit(kernel_run: KernelRun) -> None:
    """An extractor path that goes silent in a real run fails here; no totals or digests are pinned."""
    _, rows = kernel_run
    emitting = {config: sum(r["results"][config][0] > 0 for r in rows) for config in _CONFIGS_WITH_CONTENT}
    assert all(n >= _MIN_EMITTING_TICKS for n in emitting.values()), emitting


def test_kernel_run_built_in_flags_equal_the_default_flags(kernel_run: KernelRun) -> None:
    """The state a kernel builds emits what an empty flag override emits, on every tick."""
    _, rows = kernel_run
    assert [r["call"] for r in rows if r["results"]["as_built"] != r["results"]["default_flags"]] == []


# -- emitting blocks that neither the unit corpus nor the kernel scenarios reach (found by the coverage run in this ticket's test_plan.md) --

@pytest.fixture
def clean_run_state():
    EventExtractor.reset_run_state()
    yield
    EventExtractor.reset_run_state()


def test_paid_info_changed_goal_fires_when_an_information_purchase_switches_the_project(clean_run_state):
    prior, current = cognition._entity(), cognition._entity()
    prior.strategic.current_project_id = "project_a"
    current.strategic.current_project_id = "project_b"
    update = cognition._update_with_intent_results(1, [cognition._intent_result("INFORMATION_PURCHASE", source_id="prov_42")])
    events = EventExtractor.extract(cognition._state({1: prior}), cognition._state({1: current}), update, ObservabilityMode.NORMAL)
    changed = [e for e in events if e.event_type == "paid_info_changed_goal"]
    assert len(changed) == 1
    assert (changed[0].event_category, changed[0].entity_id, changed[0].payload) == ("strategy", 1, {"source_id": "prov_42"})
    assert [e.event_type for e in events].count("paid_info_transaction") == 1


def test_progression_plateau_skill_silence_fires_at_level_five_with_no_skills(clean_run_state):
    EventExtractor._last_xp_tick[1] = 58  # 2 ticks since XP moved: under the xp_rate_zero threshold, so the skill_silence branch is next
    prior = progression._entity(identity=progression._identity(evolution_points=100, evolution_level=5))
    current = progression._entity(identity=progression._identity(evolution_points=100, evolution_level=5))
    events = EventExtractor.extract(
        progression._state({1: prior}, tick=60), progression._state({1: current}, tick=60), progression._update(1), ObservabilityMode.NORMAL,
    )
    plateau = [e for e in events if e.event_type == "progression_plateau_detected"]
    assert len(plateau) == 1
    assert plateau[0].payload == {"type": "skill_silence", "level": 5}
    assert 1 in EventExtractor._emitted_plateau


def _state_with_flags_off(body: EntityState) -> AuthoritativeState:
    return replace(make_state(entities=[body], tick=10), feature_flags={flag: "OFF" for flag in FLAGS})


def _dead(body: EntityState) -> EntityState:
    return replace(body, combat=replace(body.combat, hp=0, alive=False))


def test_all_off_light_emits_one_body_died_on_the_alive_to_dead_step_only(clean_run_state: None) -> None:
    """One ``body_died`` on the step the body dies, none on the next step."""
    alive = make_entity(1, hp=100, max_hp=100)
    dead = _dead(alive)
    events = EventExtractor.extract(_state_with_flags_off(alive), _state_with_flags_off(dead), StateUpdate(), ObservabilityMode.LIGHT)
    died = [e for e in events if e.event_type == "body_died"]
    assert [(e.entity_id, e.event_category) for e in died] == [(1, "lifecycle")]
    again = EventExtractor.extract(_state_with_flags_off(dead), _state_with_flags_off(dead), StateUpdate(), ObservabilityMode.LIGHT)
    assert [e for e in again if e.event_type == "body_died"] == []


@pytest.mark.parametrize("hp_after,expected", [(0, [(1, 2, 100, True)]), (80, [])], ids=["lethal", "not_lethal"])
def test_all_off_light_emits_combat_damage_for_a_lethal_hit_only(clean_run_state: None, hp_after: int, expected: list[tuple[int, int, int, bool]]) -> None:
    """The rollback path under LIGHT reports a lethal hit and drops a routine one."""
    before = make_entity(1, hp=100, max_hp=100)
    after = replace(before, combat=replace(before.combat, hp=hp_after, alive=hp_after > 0))
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(attacker_id=2, hp_delta=hp_after - 100))})
    events = EventExtractor.extract(_state_with_flags_off(before), _state_with_flags_off(after), update, ObservabilityMode.LIGHT)
    assert [(e.entity_id, e.attacker_id, e.damage, e.is_lethal) for e in events if e.event_type == "combat_damage"] == expected
