"""Replay chunks carry no wall-clock value, so two runs of one world and seed write byte-equal chunks
(TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE).

The kernel's own update still carries the timers (the governor, `_metrics` and the perf baselines read them); only the copy handed to the
replay emit is stripped. No run id is written into a chunk, so no mask is applied: the chunks are compared raw.

An added entity is replayed with an empty `timeline`: the live one holds events with a random id and wall-clock times, and the kernel appends to it
after the emit (TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE).

The runs compared here share one process, so they cannot show a hash-seed difference; `test_replay_chunks_are_equal_across_hash_seeds.py` runs two
processes at different PYTHONHASHSEED values (TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER).
"""
from __future__ import annotations

import dataclasses
import json
import os
import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import pytest

from src.core.pregnancy import PregnancyState
from src.core.species import species_of
from src.core.state import EntityState, LifeStage
from src.core.updates import StateUpdate
from src.domains.optimization.feature_flags import FeatureMode
from src.engine.checkpoint import CanonicalStateHasher
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from tools.test_architecture.rpg_gate_run import build_kernel

TICKS = 12
WORLD = "frontier_living_world"
EMERGENCE_ON = {"ENABLE_WORLD_EMERGENCE": FeatureMode.ON}


class _Run:
    """One real kernel run with replay on; keeps the chunks, the kernel's in-memory timers and the per-tick hashes. `replay_digest_every_tick` is on by default,
    so the chunks and `tick_end_hashes` carry a state hash at every tick."""

    def __init__(self, tag: str, flags: Optional[Dict[str, Any]] = None, seed: int = 42, every_tick: bool = True,
                 prepare: Optional[Callable[[Any], None]] = None) -> None:
        run_id = f"replay_repro_{tag}_{seed}_{os.getpid()}"  # every xdist worker builds its own module fixtures
        run_dir = Path("data") / "runs" / run_id
        shutil.rmtree(run_dir, ignore_errors=True)
        kernel = build_kernel(WORLD, seed, run_id)
        kernel._profile = kernel._profile.model_copy(update={"replay_digest_every_tick": every_tick})
        if flags:
            kernel._state = replace(kernel._state, feature_flags={**kernel._state.feature_flags, **flags})
        if prepare is not None:
            prepare(kernel)
        self.tick_end_hashes: List[str] = []
        real_emit = kernel._replay.emit

        def spy(event, policy):
            if event.event_type == "TICK_END":
                self.tick_end_hashes.append(event.payload["hash"])
            return real_emit(event, policy)

        kernel._replay.emit = spy
        self.metric_keys: set = set()
        try:
            for _ in range(TICKS):
                kernel.tick_once()
                self.metric_keys |= set(kernel._metrics)
            self.phase_costs = dict(kernel._phase_costs)
            self.final_digest = CanonicalStateHasher.get_hash(kernel.state)
            self.final_metrics = dict(kernel._metrics)
        finally:
            kernel.shutdown()
        self.chunks: Dict[str, bytes] = {p.name: p.read_bytes() for p in sorted(run_dir.glob("chunk_*.json"))}
        shutil.rmtree(run_dir, ignore_errors=True)
        assert self.chunks, "the run wrote no replay chunk"

    def updates(self) -> List[dict]:
        out = []
        for raw in self.chunks.values():
            out += [e["payload"]["update"] for e in json.loads(raw) if e["event_type"] == "REFINED_UPDATE"]
        return out


def _stage_a_birth_at_the_first_tick(kernel) -> None:
    """A human mother whose litter of two is due now: the real births phase adds the newborns in the first tick."""
    state = kernel.state
    adults = [e for e in sorted(state.entities.values(), key=lambda e: e.id)
              if species_of(e) == "human" and e.identity.life_stage == LifeStage.ADULT and e.combat.alive]
    mother, father = adults[:2]
    pregnancy = PregnancyState(father_entity_id=father.id, conceived_tick=state.tick, due_tick=state.tick, litter_size=2,
                               father_genetic_profile=father.lifecycle.genetic_profile or GeneticsSystem.generate_profile_from_seed(father.id))
    carrying = replace(mother, lifecycle=replace(mother.lifecycle, pregnancy=pregnancy))
    object.__setattr__(state, "entities", {**state.entities, mother.id: carrying})


def _timer_leaves(node: Any, path: str = "") -> List[str]:
    found: List[str] = []
    if isinstance(node, dict):
        for k, v in node.items():
            found += _timer_leaves(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            found += _timer_leaves(v, f"{path}[{i}]")
    elif isinstance(node, float) and (".metric_counters." in path or ".sub_phase_costs." in path):
        found.append(path)
    return found


@pytest.fixture(scope="module")
def run_a() -> _Run:
    return _Run("a")


@pytest.fixture(scope="module")
def run_b() -> _Run:
    return _Run("b")


@pytest.fixture(scope="module")
def emergence_a() -> _Run:
    return _Run("ea", EMERGENCE_ON)


@pytest.fixture(scope="module")
def emergence_b() -> _Run:
    return _Run("eb", EMERGENCE_ON)


@pytest.fixture(scope="module")
def birth_a() -> _Run:
    return _Run("ba", prepare=_stage_a_birth_at_the_first_tick)


def test_two_runs_that_add_an_entity_write_byte_equal_replay_chunks(birth_a):
    birth_b = _Run("bb", prepare=_stage_a_birth_at_the_first_tick)
    assert sum(len(u["entities_add"]) for u in birth_a.updates()) == 2, "no entity was added: the equality below would compare nothing new"
    assert birth_a.chunks.keys() == birth_b.chunks.keys()
    assert [n for n in birth_a.chunks if birth_a.chunks[n] != birth_b.chunks[n]] == []


def test_the_replayed_timeline_copy_changes_no_hash_when_an_entity_is_added(birth_a, monkeypatch):
    monkeypatch.setattr(StateUpdate, "replay_form", lambda self: self)
    old_emit = _Run("bold", prepare=_stage_a_birth_at_the_first_tick)
    assert old_emit.tick_end_hashes == birth_a.tick_end_hashes and len(birth_a.tick_end_hashes) == TICKS and all(birth_a.tick_end_hashes)
    assert old_emit.final_digest == birth_a.final_digest


def test_two_runs_of_one_world_and_seed_write_byte_equal_replay_chunks(run_a, run_b):
    assert run_a.chunks.keys() == run_b.chunks.keys()
    assert [n for n in run_a.chunks if run_a.chunks[n] != run_b.chunks[n]] == []


def test_two_world_emergence_runs_write_byte_equal_replay_chunks(emergence_a, emergence_b):
    assert emergence_a.chunks.keys() == emergence_b.chunks.keys()
    assert [n for n in emergence_a.chunks if emergence_a.chunks[n] != emergence_b.chunks[n]] == []


def test_the_world_emergence_flag_really_ran_the_phase(emergence_a):
    # Otherwise the world-emergence reproducibility test would pass without ever touching `world_emergence_ms`.
    assert "world_emergence_ms" in emergence_a.metric_keys


@pytest.mark.parametrize("name", ["run_a", "emergence_a"])
def test_no_float_timer_is_left_in_a_replayed_update(name, request):
    run = request.getfixturevalue(name)
    leaves = sorted({leaf for upd in run.updates() for leaf in _timer_leaves({"update": upd}, "payload")})
    assert leaves == [], f"float leaves under the replayed metric_counters / sub_phase_costs: {leaves[:5]}"


def test_counts_stay_in_the_replayed_update(emergence_a):
    counters = emergence_a.updates()[-1]["metric_counters"]
    assert counters.get("cooperation_evaluations") is not None and "phase_runs" in counters
    assert "aggregates_generated" in counters


def test_the_kernel_keeps_the_timers_the_governor_and_the_perf_baselines_read(emergence_a):
    assert "cooperation_phase_ms" in emergence_a.metric_keys and "world_emergence_ms" in emergence_a.metric_keys
    assert len(emergence_a.phase_costs) >= 23, sorted(emergence_a.phase_costs)
    assert all(isinstance(v, float) for v in emergence_a.phase_costs.values())


def test_replay_form_does_not_change_the_final_hash_or_any_tick_end_hash(run_a, monkeypatch):
    """The old emit (replay_form returns self) and the new one give the same TICK_END hashes and the same final canonical digest."""
    monkeypatch.setattr(StateUpdate, "replay_form", lambda self: self)
    old_emit = _Run("old")
    assert old_emit.tick_end_hashes == run_a.tick_end_hashes and len(run_a.tick_end_hashes) == TICKS
    assert all(run_a.tick_end_hashes), "a null hash would make the equality above compare nothing"
    assert old_emit.final_digest == run_a.final_digest
    old_leaves = {leaf for upd in old_emit.updates() for leaf in _timer_leaves({"update": upd}, "payload")}
    assert old_leaves, "the old emit does carry the timers: this is the control for the equality above"


def test_two_runs_with_the_per_tick_digest_off_write_byte_equal_chunks_with_one_computed_run_start():
    first, second = _Run("off_a", every_tick=False), _Run("off_b", every_tick=False)
    assert first.chunks.keys() == second.chunks.keys()
    assert [n for n in first.chunks if first.chunks[n] != second.chunks[n]] == []
    assert first.tick_end_hashes == [None] * TICKS
    for run in (first, second):
        starts = [e for raw in run.chunks.values() for e in json.loads(raw) if e["event_type"] == "RUN_START"]
        assert len(starts) == 1 and starts[0]["payload"]["hash"] and starts[0]["payload"]["digest_status"] == "computed"


# --- StateUpdate.replay_form / WALL_CLOCK_METRIC_KEYS -------------------------------------------------------------------------------

def test_the_named_set_is_exactly_the_two_writers_keys():
    from src.core.updates import WALL_CLOCK_METRIC_KEYS

    assert WALL_CLOCK_METRIC_KEYS == frozenset({"cooperation_phase_ms", "world_emergence_ms"})


def test_replay_form_drops_exactly_the_named_keys_and_empties_the_sub_phase_costs():
    upd = StateUpdate(sub_phase_costs={"combat_engagement": 17.3},
                      metric_counters={"cooperation_phase_ms": 0.3, "world_emergence_ms": 1.2, "cooperation_evaluations": 4,
                                       "some_other_ms": 7, "phase_runs": 3})
    form = upd.replay_form()
    assert form.sub_phase_costs == {}
    assert form.metric_counters == {"cooperation_evaluations": 4, "some_other_ms": 7, "phase_runs": 3}
    assert dataclasses.replace(form, sub_phase_costs=upd.sub_phase_costs, metric_counters=upd.metric_counters) == upd


def test_replay_form_never_mutates_self():
    upd = StateUpdate(sub_phase_costs={"a": 1.0}, metric_counters={"cooperation_phase_ms": 0.3, "phase_runs": 3})
    upd.replay_form()
    assert upd.sub_phase_costs == {"a": 1.0} and upd.metric_counters == {"cooperation_phase_ms": 0.3, "phase_runs": 3}


@pytest.mark.parametrize("sub,counters", [({}, {}), (None, None), (None, {"phase_runs": 1}), ({"a": 1.0}, None)])
def test_replay_form_handles_empty_and_none_fields(sub, counters):
    upd = StateUpdate()
    object.__setattr__(upd, "sub_phase_costs", sub)
    object.__setattr__(upd, "metric_counters", counters)
    form = upd.replay_form()
    assert form.sub_phase_costs == {}
    assert form.metric_counters == ({} if counters is None else counters)


def test_replay_form_leaves_is_noop_alone_for_the_kernels_own_update():
    timers_only = StateUpdate(sub_phase_costs={"a": 1.0}, metric_counters={"cooperation_phase_ms": 0.3})
    before = timers_only.is_noop
    timers_only.replay_form()
    assert timers_only.is_noop == before


def test_replay_form_gives_an_added_entity_its_own_empty_timeline_and_keeps_every_component():
    entity = EntityState(id=7, kind="human", init_position=(3.0, 4.0), init_group_id=2, init_properties={"archetype_id": "human_villager"})
    entity.timeline.append("live event")
    upd = StateUpdate(entities_add=[entity])
    copy = upd.replay_form().entities_add[0]
    assert list(copy.timeline) == [] and copy.timeline is not entity.timeline
    assert copy == entity and copy.to_canonical_dict() == entity.to_canonical_dict()
    for f in dataclasses.fields(EntityState):
        if not f.name.startswith("_") and f.name != "timeline":
            assert getattr(copy, f.name) is getattr(entity, f.name), f.name
    assert upd.entities_add[0] is entity and list(entity.timeline) == ["live event"]  # the kernel's own update and entity are untouched


def test_replay_form_leaves_an_empty_entities_add_as_it_is():
    upd = StateUpdate(metric_counters={"phase_runs": 1})
    assert upd.replay_form().entities_add is upd.entities_add
