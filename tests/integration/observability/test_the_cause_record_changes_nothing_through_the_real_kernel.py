"""The cause record through the real kernel (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES).

Switched on it must leave the state hash of every tick as it was switched off, in mode OFF and in LIGHT; it writes a complete file and leaves no thread behind; off, it writes and starts nothing; two kernels in one process write two files.
"""
from __future__ import annotations

import json
import shutil
import threading
from pathlib import Path
from typing import List

import pytest

from src.engine.checkpoint import CanonicalStateHasher
from src.observability.config import ObservabilityConfig, ObservabilityMode
from tools.test_architecture.rpg_gate_run import build_kernel

pytestmark = pytest.mark.integration

WORLD, SEED, TICKS = "frontier_living_world", 42, 40
STAGED_HUNGER = 94.0  # just under the starving line (95): the body crosses it within the run


@pytest.fixture(autouse=True)
def _mode_is_restored():
    yield
    ObservabilityConfig.set_override_mode(None)


def _run(run_id: str, record_dir: Path | None, monkeypatch, ticks: int = TICKS, stage_hunger: float | None = None) -> List[str]:
    if record_dir is None:
        monkeypatch.delenv("OBS_CAUSE_RECORD_DIR", raising=False)
    else:
        monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(record_dir))
    kernel = build_kernel(WORLD, SEED, run_id)
    hashes: List[str] = []
    try:
        if stage_hunger is not None:  # the same staging in both arms: a hungry body beside a corpse its taboo refuses
            _stage_a_hungry_human_at_a_person_corpse(kernel, hunger=stage_hunger)
        for _ in range(ticks):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
    finally:
        kernel.shutdown()
        shutil.rmtree(Path("data") / "runs" / run_id, ignore_errors=True)
    return hashes


def _live_threads() -> set:
    """Threads by identity: the drain worker is named for the observability queue, not for the record, so a name filter would never see it."""
    return {t for t in threading.enumerate() if t.is_alive()}


def _rows(path: Path) -> List[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("mode", [ObservabilityMode.OFF, ObservabilityMode.LIGHT])
def test_the_state_hash_of_every_tick_is_the_same_with_the_record_on_and_off(tmp_path, monkeypatch, mode):
    ObservabilityConfig.set_override_mode(mode)
    off = _run(f"cause_twin_off_{mode.name}", None, monkeypatch, stage_hunger=STAGED_HUNGER)
    assert list(tmp_path.iterdir()) == []
    on = _run(f"cause_twin_on_{mode.name}", tmp_path, monkeypatch, stage_hunger=STAGED_HUNGER)
    assert on == off
    (record,) = sorted(tmp_path.glob("cause_record_*.jsonl"))
    rows = _rows(record)
    assert rows[0]["type"] == "header" and rows[-1]["type"] == "footer"
    footer = rows[-1]
    assert footer["counts"] and footer["dropped"] == 0 and footer["errors"] == 0 and footer["write_failures"] == 0
    assert sum(footer["counts"].values()) == len(rows) - 1  # every row but the footer, the header included
    kinds = {r["type"] for r in rows}
    # An equal hash is worth something only if the record had something to say: the staged body crosses the starving line and is refused the corpse.
    assert {"food_known", "food_true", "refusal"} <= kinds, sorted(kinds)


def test_the_record_leaves_no_thread_and_a_run_without_it_starts_none(tmp_path, monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    before = _live_threads()
    _run("cause_thread_off", None, monkeypatch, ticks=3)
    assert _live_threads() - before == set()
    _run("cause_thread_on", tmp_path, monkeypatch, ticks=3)
    assert _live_threads() - before == set()


def test_control_a_leaked_thread_is_caught_by_identity():
    before = _live_threads()
    stop = threading.Event()
    leaked = threading.Thread(target=stop.wait, name="observability-drain-worker", daemon=True)
    leaked.start()
    try:
        assert _live_threads() - before == {leaked}
    finally:
        stop.set()
        leaked.join()


def test_two_kernels_in_one_process_write_two_complete_files(tmp_path, monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    _run("cause_two_a", tmp_path, monkeypatch, ticks=3)
    _run("cause_two_b", tmp_path, monkeypatch, ticks=3)
    files = sorted(tmp_path.glob("cause_record_*.jsonl"))
    assert len(files) == 2
    for path in files:
        rows = _rows(path)
        assert rows[0]["type"] == "header" and rows[-1]["type"] == "footer"


def _stage_a_hungry_human_at_a_person_corpse(kernel, held_eat: bool = False, hunger: float = 97.0) -> int:
    """The first living human gets a hunger objective that names a corpse of a human on its own tile: the real pipeline then fails the EAT on the taboo.
    Like a real scavenge step the objective carries the corpse's tile as its target position; without one the arrival step finds nothing to arrive at (the first staging's fault)."""
    from dataclasses import replace

    from src.core.state import CorpseState, ItemStack
    from src.core.strategic import ObjectiveKind, ObjectiveState, ObjectiveStatus, ProjectState
    from src.core.death_cause import DeathCause, DeathRecord
    from src.ai.goals.food_observation import identity_of

    state = kernel.state
    humans = sorted(e.id for e in state.entities.values() if e.combat.alive and e.lifecycle.active and identity_of(e)[0] == "human")
    eater_id, dead_id = humans[0], humans[1]
    eater, dead = state.entities[eater_id], state.entities[dead_id]
    corpse = CorpseState(id=1000990, original_entity_id=dead_id, position=eater.navigation.position, items=[ItemStack("raw_meat", 3)], decay_tick=state.tick + 500)
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0), lifecycle=replace(dead.lifecycle, death_record=DeathRecord(cause=DeathCause.COMBAT, tick=state.tick)))
    project = ProjectState(id="p", kind="hunger", active_objective_id="o", objectives=[ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=str(corpse.id), target_position=corpse.position, status=ObjectiveStatus.ACTIVE)])
    eater = replace(eater, strategic=replace(eater.strategic, projects={"p": project}, current_project_id="p", current_objective_id="o"),
                    biological=replace(eater.biological, hunger=hunger))
    if held_eat:  # the task the two real builders write (arrival at a hunger corpse; eating in place): an EAT that names the corpse
        eater = replace(eater, task=replace(eater.task, payload={"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": corpse.id}))
    object.__setattr__(state, "entities", {**state.entities, eater_id: eater, dead_id: dead})
    object.__setattr__(state, "corpses", {**(state.corpses or {}), corpse.id: corpse})
    return eater_id


def test_a_real_refused_corpse_names_the_corpse_and_the_taboo(tmp_path, monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(tmp_path))
    kernel = build_kernel(WORLD, SEED, "cause_real_eat")
    try:
        eater_id = _stage_a_hungry_human_at_a_person_corpse(kernel)
        for _ in range(6):
            kernel.tick_once()
    finally:
        kernel.shutdown()
        shutil.rmtree(Path("data") / "runs" / "cause_real_eat", ignore_errors=True)
    (record,) = tmp_path.glob("cause_record_*.jsonl")
    refusals = [r for r in _rows(record) if r["type"] == "refusal" and r["eid"] == eater_id]
    # The arrival step takes a corpse as a loot, so the real refusal is a loot row; the EAT-task path (an emitted SOURCE_DEPLETED made derived) is the unit test's.
    assert refusals, "no refusal reached the record"
    assert refusals[0]["target"] == "CORPSE:1000990" and refusals[0]["reason"] == "food_taboo" and refusals[0]["basis"] == "derived" and refusals[0]["verb"] == "loot"


def test_a_real_held_eat_task_on_a_person_corpse_is_one_derived_eat_refusal(tmp_path, monkeypatch):
    """The EAT-task path through the real kernel: the router's SOURCE_DEPLETED becomes one derived row naming the taboo (not two, not the emitted reason)."""
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    monkeypatch.setenv("OBS_CAUSE_RECORD_DIR", str(tmp_path))
    kernel = build_kernel(WORLD, SEED, "cause_real_held_eat")
    try:
        eater_id = _stage_a_hungry_human_at_a_person_corpse(kernel, held_eat=True)
        for _ in range(2):
            kernel.tick_once()
    finally:
        kernel.shutdown()
        shutil.rmtree(Path("data") / "runs" / "cause_real_held_eat", ignore_errors=True)
    (record,) = tmp_path.glob("cause_record_*.jsonl")
    rows = _rows(record)
    eats = [r for r in rows if r["type"] == "refusal" and r["eid"] == eater_id and r["verb"] == "eat"]
    assert len(eats) == 1, [r for r in rows if r["type"] == "refusal"]
    assert eats[0]["target"] == "CORPSE:1000990" and eats[0]["reason"] == "food_taboo" and eats[0]["basis"] == "derived"
    assert rows[-1]["unexplained_refusals"] == 0 and rows[-1]["unresolved_eat_targets"] == 0
