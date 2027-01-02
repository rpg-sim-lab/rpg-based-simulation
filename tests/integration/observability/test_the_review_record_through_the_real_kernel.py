"""The review record through the real kernel (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE).

Switched on it leaves the state hash of every tick as it was switched off, in mode OFF and LIGHT; it writes a row for every tick the governor holds in
SURVIVAL; replaying its deltas from any key gives the fields the state had on every tick; another process reads whole lines while the run goes; two
kernels write two files; no thread is left behind; switched off it writes and starts nothing. The control of every claim is the same run switched off.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from src.ai.goals.kind_group import is_person
from src.config.profiles import PROD_SMALL
from src.core.fight import FightOpponent, FightRecord
from src.core.governance import RuntimeMode
from src.core.pregnancy import PregnancyState
from src.core.species import species_of
from src.core.state import TaskComponent
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.observability import review_record
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.reporting.artifact_repository import RunArtifactRepository
from src.observability.review_record import load_review_settings
from src.observability.review_record_rows import body_fields
from src.platform.rng import DeterministicRNG
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.chosen_fight import choosing, struck_by
from tests.helpers.held_still import neither_steps_nor_strikes
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tools.test_architecture.rpg_gate_run import build_kernel

pytestmark = pytest.mark.integration

WORLD, SEED = "frontier_living_world", 42
MOTHER_KIND = "wolf"  # not a person: the staged birth and the movement rows cover a kind that is not a person


@pytest.fixture(autouse=True)
def _mode_is_restored():
    yield
    ObservabilityConfig.set_override_mode(None)


def _switch(monkeypatch, on: bool) -> None:
    if on:
        monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    else:
        monkeypatch.delenv("OBS_REVIEW_RECORD", raising=False)


def _record_path(run_id: str) -> Path:
    return Path(RunArtifactRepository().resolve_path(run_id, "review_record"))


def _rows(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _live_threads() -> set:
    return {t for t in threading.enumerate() if t.is_alive()}


def _stage(kernel) -> int:
    """In both arms alike: a wolf mother due at the first births check (tick 0), an arrival within the run; and a goblin at 1 HP that neither steps nor
    strikes, on the tile of a townsperson whose fight with it is already open and whose blow is due: a death in a fight within the run. The world's own fights
    kill inside 40 ticks only by chance."""
    state = kernel.state
    living = sorted((e for e in state.entities.values() if e.combat.alive and e.lifecycle.active), key=lambda e: e.id)
    wolves = [e for e in living if species_of(e) == MOTHER_KIND]
    mother, father = wolves[0], wolves[1]
    pregnancy = PregnancyState(father_entity_id=father.id, conceived_tick=0, due_tick=0, litter_size=1, father_gift=father.lifecycle.birth_gift)
    mother = replace(mother, lifecycle=replace(mother.lifecycle, pregnancy=pregnancy))
    striker = next(e for e in living if e.kind == "human")
    victim = next(e for e in living if e.kind == "goblin")
    victim = replace(victim, navigation=replace(victim.navigation, position=striker.navigation.position), combat=replace(victim.combat, hp=1))
    victim = neither_steps_nor_strikes(victim)
    record = FightRecord((FightOpponent(victim.id, 1, None, taken=1),), started_tick=state.tick, last_blow_tick=state.tick, own_level=1, own_band=None)
    striker = struck_by(choosing(striker, victim.id), victim.id, tick=state.tick)
    striker = replace(striker, combat=replace(striker.combat, readiness=100.0, fight_record=record),
                      identity=replace(striker.identity, personality=replace(striker.identity.personality, bravery=1.0)),
                      task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": victim.id}))
    object.__setattr__(state, "entities", {**state.entities, mother.id: mother, striker.id: striker, victim.id: victim})
    return mother.id


def _followed(prior, current) -> Dict[int, Dict[str, Any]]:
    """What a reader must hold for a tick: every body alive in it, and every body that was alive the tick before (its death tick)."""
    return {eid: body_fields(e, load_review_settings()) for eid, e in current.entities.items()
            if e.combat.alive or (eid in prior.entities and prior.entities[eid].combat.alive)}


def _run(run_id: str, monkeypatch, on: bool, ticks: int, stage: bool = True, kernel=None, oracle: bool = False) -> Dict[str, Any]:
    _switch(monkeypatch, on)
    run_id = f"{run_id}_{uuid.uuid4().hex[:8]}"  # no run id or folder shared with another test or a parallel worker
    kernel = kernel or build_kernel(WORLD, SEED, run_id)
    hashes: List[str] = []
    expected: Dict[int, Dict[int, Dict[str, Any]]] = {}
    staged: Optional[int] = None
    try:
        if stage:
            staged = _stage(kernel)
        if oracle:
            expected[kernel.state.tick] = {eid: body_fields(e, load_review_settings()) for eid, e in kernel.state.entities.items() if e.combat.alive}
        for _ in range(ticks):
            prior = kernel.state
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
            if oracle:
                expected[kernel.state.tick] = _followed(prior, kernel.state)
        species = {eid: species_of(e) for eid, e in kernel.state.entities.items()}
        people = {eid for eid, e in kernel.state.entities.items() if is_person(e)}
    finally:
        kernel.shutdown()
    path = _record_path(run_id)
    rows = _rows(path) if path.exists() else None
    shutil.rmtree(path.parent, ignore_errors=True)
    return {"run_id": run_id, "hashes": hashes, "rows": rows, "expected": expected, "staged": staged, "species": species, "people": people}


def _replay(rows: List[Dict[str, Any]], from_key_tick: int) -> Dict[int, Dict[int, Dict[str, Any]]]:
    """A reader: from the key at ``from_key_tick``, apply each tick's deltas; a body that was dead at the last row, or is marked gone, is dropped."""
    frames: Dict[int, Dict[int, Dict[str, Any]]] = {}
    view: Optional[Dict[int, Dict[str, Any]]] = None
    gone: set = set()
    for row in rows:
        if row["type"] == "key" and (view is not None or row["t"] == from_key_tick):
            view = {int(k): dict(v) for k, v in row["bodies"].items()}
        elif row["type"] == "mark" and row["kind"] == "gone":
            gone.add(row["body"])
            continue
        elif row["type"] == "tick" and view is not None:
            view = {eid: f for eid, f in view.items() if f["alive"] and eid not in gone}
            for k, delta in row["bodies"].items():
                view.setdefault(int(k), {}).update(delta)
        else:
            continue
        gone = set()
        frames[row["t"]] = copy.deepcopy(view)
    return frames


@pytest.mark.parametrize("mode", [ObservabilityMode.OFF, ObservabilityMode.LIGHT])
def test_the_state_hash_of_every_tick_is_the_same_with_the_record_on_and_off(monkeypatch, mode):
    ObservabilityConfig.set_override_mode(mode)
    off = _run(f"review_twin_off_{mode.name}", monkeypatch, on=False, ticks=40)
    on = _run(f"review_twin_on_{mode.name}", monkeypatch, on=True, ticks=40)
    assert off["rows"] is None
    assert on["hashes"] == off["hashes"]
    rows = on["rows"]
    assert rows[0]["type"] == "header" and rows[-1]["type"] == "footer"
    assert rows[-1]["dropped"] == 0 and rows[-1]["errors"] == 0 and rows[-1]["write_failures"] == 0
    assert [r["seq"] for r in rows] == list(range(len(rows)))
    # An equal hash is worth something only if the record had something to say: the staged arrival and death are in it.
    kinds = {r["kind"] for r in rows if r["type"] == "mark"}
    assert {"arrival", "death"} <= kinds, sorted(kinds)


def test_a_real_run_records_arrival_death_and_movement_for_two_kinds_one_not_a_person(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    run = _run("review_marks", monkeypatch, on=True, ticks=40)
    rows, mother, species, people = run["rows"], run["staged"], run["species"], run["people"]
    arrivals = [r for r in rows if r["type"] == "mark" and r["kind"] == "arrival"]
    born = [r for r in arrivals if isinstance(r["how"], dict) and r["how"]["kind"] == "BIRTH" and r["how"]["parents"][0] == mother]
    assert len(born) == 1, arrivals
    newborn = born[0]["body"]
    assert species[newborn] == MOTHER_KIND and newborn not in people
    assert any(r["type"] == "body" and r["id"] == newborn and r["parents"] == born[0]["how"]["parents"] for r in rows)
    deaths = [r for r in rows if r["type"] == "mark" and r["kind"] == "death"]
    assert deaths and all(d["cause"] for d in deaths), deaths
    assert len({d["body"] for d in deaths}) == len(deaths)  # one mark per death
    dead, death_tick = deaths[0]["body"], deaths[0]["t"]
    death_row = next(r for r in rows if r["type"] in ("tick", "key") and r["t"] == death_tick)
    assert death_row["bodies"][str(dead)]["alive"] is False and death_row["bodies"][str(dead)]["hp"] == 0
    assert not any(r["type"] == "tick" and r["t"] > death_tick and str(dead) in r["bodies"] for r in rows)  # no field rows after the death tick
    moved = {int(k) for r in rows if r["type"] == "tick" for k, d in r["bodies"].items() if "position" in d}
    assert moved & people and moved - people, "movement rows for a person and for a kind that is not one"


def test_replaying_the_deltas_from_any_key_gives_the_fields_of_every_tick(monkeypatch, tmp_path):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    settings = tmp_path / "review_record.yaml"  # a short key interval keeps three keys inside the test's time budget
    settings.write_text("keyframe_every_ticks: 20\nsize_cap_mb: 200\nneed_step: 5\n", encoding="utf-8")
    monkeypatch.setattr(review_record, "SETTINGS_FILE", settings)
    run = _run("review_round_trip", monkeypatch, on=True, ticks=45, oracle=True)
    rows, expected = run["rows"], run["expected"]
    keys = [r["t"] for r in rows if r["type"] == "key"]
    assert keys == [0, 20, 40]
    for key_tick in keys:
        frames = _replay(rows, key_tick)
        ticks = [t for t in expected if t >= key_tick]
        assert sorted(frames) == ticks
        for t in ticks:
            # the bar is held as its last written pair, which a reader runs on by its line (test_the_record_shows_needs_and_the_running_action)
            assert _without_bar(frames[t]) == _without_bar(expected[t]), f"tick {t} from key {key_tick}"


def _without_bar(frame: Dict[int, Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
    return {eid: {name: value for name, value in fields.items() if name != "readiness"} for eid, fields in frame.items()}


class _HeldGovernor(PinnedNormalGovernor):
    """The pinned governor, but the mode it indicates is set by the test between ticks."""

    held = RuntimeMode.NORMAL

    def _get_indicated_mode(self, profile, signals):
        return self.held


def test_ticks_the_governor_holds_in_survival_each_have_a_row_and_the_mode_change_shows(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    _switch(monkeypatch, True)
    spec, context = WorldRepository("data/worlds").load_world_with_context(WORLD)
    state, _ = WorldCompiler.compile(spec, SEED, context=context)
    governor = _HeldGovernor()
    run_id = f"review_survival_{uuid.uuid4().hex[:8]}"
    kernel = Kernel(PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state, DeterministicRNG(SEED), governor=governor,
                    executor=LocalSequentialExecutor(), flags={"audit_mode": True, "no_frame_pacing": True}, run_id=run_id)
    survival_ticks = []
    try:
        for i in range(30):
            governor.held = RuntimeMode.SURVIVAL if 5 <= i < 20 else RuntimeMode.NORMAL
            kernel.tick_once()
            if kernel.state.current_mode == RuntimeMode.SURVIVAL:
                survival_ticks.append(kernel.state.tick)
    finally:
        kernel.shutdown()
    path = _record_path(run_id)
    rows = _rows(path)
    shutil.rmtree(path.parent, ignore_errors=True)
    assert len(survival_ticks) >= 10, survival_ticks
    per_tick = [r["t"] for r in rows if r["type"] in ("tick", "key")]
    assert per_tick == list(range(0, 31))
    first = survival_ticks[0]
    assert next(r for r in rows if r["type"] in ("tick", "key") and r["t"] == first)["mode"] == "SURVIVAL"
    assert all("mode" not in r for r in rows if r["type"] == "tick" and first < r["t"] <= survival_ticks[-1])  # written only when it changes


_READER = """
import json, sys
data = open(sys.argv[1], "rb").read().decode("utf-8")
lines = data.split("\\n")
whole = [json.loads(line) for line in lines[:-1]]  # the text after the last newline is a line still being written
print(json.dumps({"rows": len(whole), "last_t": max((r["t"] for r in whole if r.get("type") in ("tick", "key")), default=-1),
                  "footer": any(r.get("type") == "footer" for r in whole)}))
"""


def test_another_process_reads_whole_lines_up_to_a_recent_tick_while_the_run_goes(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    _switch(monkeypatch, True)
    run_id = f"review_live_{uuid.uuid4().hex[:8]}"
    kernel = build_kernel(WORLD, SEED, run_id)
    path = _record_path(run_id)
    try:
        for _ in range(10):
            kernel.tick_once()
        seen = {"last_t": -1}
        deadline = time.monotonic() + 20
        while seen["last_t"] < kernel.state.tick and time.monotonic() < deadline:
            out = subprocess.run([sys.executable, "-c", _READER, str(path)], capture_output=True, text=True, check=True)
            seen = json.loads(out.stdout)
            time.sleep(0.05)
        assert seen["last_t"] == kernel.state.tick and seen["rows"] > 10 and not seen["footer"], seen
    finally:
        kernel.shutdown()
        shutil.rmtree(path.parent, ignore_errors=True)


def test_two_kernels_in_one_process_write_two_files_and_leave_no_thread(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    before = _live_threads()
    a = _run("review_two_a", monkeypatch, on=True, ticks=3, stage=False)
    b = _run("review_two_b", monkeypatch, on=True, ticks=3, stage=False)
    assert _live_threads() - before == set()
    assert a["run_id"] != b["run_id"]
    for run in (a, b):
        assert run["rows"][0]["run_id"] == run["run_id"] and run["rows"][-1]["type"] == "footer"


def test_switched_off_there_is_no_file_and_no_thread(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    before = _live_threads()
    run = _run("review_off", monkeypatch, on=False, ticks=3, stage=False)
    assert run["rows"] is None
    assert _live_threads() - before == set()


def test_a_run_that_raises_and_is_then_shut_down_closes_the_file_and_its_thread(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    _switch(monkeypatch, True)
    before = _live_threads()
    run_id = f"review_raises_{uuid.uuid4().hex[:8]}"
    observe = Kernel._phase_observability

    def observe_then_raise(self, *args, **kwargs):
        observe(self, *args, **kwargs)
        if self.state.tick >= 2:
            raise RuntimeError("a phase failed")

    monkeypatch.setattr(Kernel, "_phase_observability", observe_then_raise)  # the kernel has slots: patched on the class, before it is built
    kernel = build_kernel(WORLD, SEED, run_id)
    path = _record_path(run_id)
    try:
        with pytest.raises(RuntimeError, match="a phase failed"):
            for _ in range(5):
                kernel.tick_once()
    finally:
        kernel.shutdown()
    try:
        rows = _rows(path)
        assert rows[-1]["type"] == "footer" and rows[-1]["reason"] == "shutdown"
        assert _live_threads() - before == set()
    finally:
        shutil.rmtree(path.parent, ignore_errors=True)


def test_two_short_runs_of_the_same_world_and_seed_write_the_same_rows(monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    a = _run("review_same_a", monkeypatch, on=True, ticks=5, stage=False)
    b = _run("review_same_b", monkeypatch, on=True, ticks=5, stage=False)

    def without_run_id(rows):
        return [json.dumps({k: v for k, v in r.items() if k != "run_id"}, sort_keys=True) for r in rows]

    assert without_run_id(a["rows"]) == without_run_id(b["rows"])
