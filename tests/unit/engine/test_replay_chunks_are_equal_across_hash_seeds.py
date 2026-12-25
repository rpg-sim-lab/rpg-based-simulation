"""Two processes of one world and seed at different PYTHONHASHSEED values write byte-equal replay chunks
(TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER).

`ReplaySink._clean_for_json` writes a set or frozenset in a sorted, type-stable order. Before, it wrote a set in iteration order, which for strings follows
the hash seed: a newborn's `identity.traits` (and any `dirty_set` string set) could be written in another order by another process. The runs compared
here are separate processes, so their string hashes really differ; the in-process tests in `test_replay_chunks_are_reproducible.py` cannot show this.

Only the added-entity run failed before the fix: on main at 9fabe2a8c the 200-tick run without an added entity writes no string set with two or more
members, so it is a guard that the equality holds over two chunks, not a red test.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

from src.engine.checkpoint import CanonicalStateHasher
from src.engine.replay_sink import ReplaySink
from tests.unit.engine.test_replay_chunks_are_reproducible import (
    _stage_a_birth_at_the_first_tick,
)
from tools.test_architecture.rpg_gate_run import build_kernel

WORLD = "frontier_living_world"
SEED = 42
HASH_SEEDS = ("0", "7")


def _replayed_updates(chunks: Dict[str, bytes]) -> List[dict]:
    return [e["payload"]["update"] for raw in chunks.values() for e in json.loads(raw) if e["event_type"] == "REFINED_UPDATE"]


def child_run(tag: str, ticks: int, add_entity: bool) -> None:
    """Runs in a child process: one real kernel run with replay and the per-tick digest on. Prints the chunk digests, the hashes and the added traits."""
    run_id = f"replay_hashseed_{tag}_{os.getpid()}"
    run_dir = Path("data") / "runs" / run_id
    shutil.rmtree(run_dir, ignore_errors=True)
    kernel = build_kernel(WORLD, SEED, run_id)
    kernel._profile = kernel._profile.model_copy(update={"replay_digest_every_tick": True})
    if add_entity:
        _stage_a_birth_at_the_first_tick(kernel)
    tick_end_hashes: List[Any] = []
    real_emit = kernel._replay.emit

    def spy(event: Any, policy: Any) -> Any:
        if event.event_type == "TICK_END":
            tick_end_hashes.append(event.payload["hash"])
        return real_emit(event, policy)

    kernel._replay.emit = spy
    try:
        for _ in range(ticks):
            kernel.tick_once()
        final_digest = CanonicalStateHasher.get_hash(kernel.state)
    finally:
        kernel.shutdown()
    chunks = {p.name: p.read_bytes() for p in sorted(run_dir.glob("chunk_*.json"))}
    shutil.rmtree(run_dir, ignore_errors=True)
    added = [a for u in _replayed_updates(chunks) for a in u.get("entities_add") or []]
    print(json.dumps({"chunks": {n: hashlib.sha256(b).hexdigest() for n, b in chunks.items()}, "tick_end_hashes": tick_end_hashes,
                      "final_digest": final_digest, "added": len(added), "traits": [a["identity"]["traits"] for a in added],
                      "string_hash": hash("replay")}))


def _runs_at_both_hash_seeds(tag: str, ticks: int, add_entity: bool) -> List[Dict[str, Any]]:
    """Starts one child per hash seed at once and returns their reports in HASH_SEEDS order."""
    code = f"from tests.unit.engine.test_replay_chunks_are_equal_across_hash_seeds import child_run; child_run({tag!r}, {ticks}, {add_entity})"
    procs = [subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "PYTHONHASHSEED": h, "PYTHONPATH": os.getcwd()},
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=os.getcwd()) for h in HASH_SEEDS]
    reports = []
    try:
        for proc in procs:
            out, err = proc.communicate()
            assert proc.returncode == 0, err[-3000:]
            reports.append(json.loads(out.strip().splitlines()[-1]))
    finally:
        for proc in procs:  # a timeout in the parent must not leave a child writing into data/runs
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    assert reports[0]["string_hash"] != reports[1]["string_hash"], "the children hashed strings alike: the hash seeds did not differ"
    return reports


def _assert_equal_runs(first: Dict[str, Any], second: Dict[str, Any]) -> None:
    assert first["chunks"].keys() == second["chunks"].keys()
    assert [n for n in first["chunks"] if first["chunks"][n] != second["chunks"][n]] == []
    assert first["tick_end_hashes"] == second["tick_end_hashes"] and all(first["tick_end_hashes"]), "a null hash would compare nothing"
    assert first["final_digest"] == second["final_digest"]


@pytest.mark.slow
def test_two_hash_seeds_write_byte_equal_chunks_when_an_entity_is_added() -> None:
    """The newborns' trait sets are written in one order whatever the hash seed (this failed on chunk_0000 before the fix)."""
    first, second = _runs_at_both_hash_seeds("birth", 12, True)
    assert first["added"] == 2, "no entity was added: the equality below would compare nothing new"
    assert any(len(t) > 1 for t in first["traits"]), "no newborn holds two traits: the run writes no string set whose order could differ"
    _assert_equal_runs(first, second)


@pytest.mark.slow
@pytest.mark.resource_budget_large
def test_two_hash_seeds_write_byte_equal_chunks_over_two_hundred_ticks() -> None:
    """Two hundred ticks with no added entity give equal chunks, equal TICK_END hashes and an equal final digest at both hash seeds."""
    first, second = _runs_at_both_hash_seeds("plain", 200, False)
    assert first["added"] == 0 and len(first["chunks"]) >= 2
    _assert_equal_runs(first, second)


def test_a_string_set_is_written_in_sorted_order() -> None:
    """A set or frozenset of strings is written sorted, also inside a mapping."""
    sink = ReplaySink.__new__(ReplaySink)
    assert sink._clean_for_json({"traits": {"swift", "brave", "keen"}}) == {"traits": ["brave", "keen", "swift"]}
    assert sink._clean_for_json(frozenset({"hometown", "goblin_camp"})) == ["goblin_camp", "hometown"]


def test_a_mixed_set_is_written_in_one_type_stable_order_without_a_type_error() -> None:
    """Numbers come first by value, then the other members by their JSON text; sorting never compares a str with an int."""
    sink = ReplaySink.__new__(ReplaySink)
    assert sink._clean_for_json({3, "b", 10, "a", None}) == [3, 10, "a", "b", None]
    assert sink._clean_for_json({30, 2, 11}) == [2, 11, 30]
    nan = float("nan")  # unequal to itself, so it is placed by its JSON text after every number
    assert json.dumps(sink._clean_for_json({nan, 2.5, 1})) == json.dumps(sink._clean_for_json({1, nan, 2.5})) == "[1, 2.5, NaN]"


def test_a_list_keeps_its_own_order() -> None:
    """Only sets are sorted: a list or tuple is written in the order it holds."""
    sink = ReplaySink.__new__(ReplaySink)
    assert sink._clean_for_json(["b", "a"]) == ["b", "a"] and sink._clean_for_json(("z", "y")) == ["z", "y"]
