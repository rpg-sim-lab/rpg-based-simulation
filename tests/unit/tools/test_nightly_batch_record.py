"""TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS: the record is packed out of the run folder and its state is listed."""
from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

import pytest

from tools.test_architecture import nightly_batch_compare as compare
from tools.test_architecture import nightly_batch_record as record
from tools.test_architecture import nightly_batch_runs as runs

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "review_record" / "frontier_living_world_42.jsonl"
ROWS = FIXTURE.read_bytes().splitlines(keepends=True)


def _kept(tmp_path: Path, lines, seed: int = 42):
    run_dir = tmp_path / "runs" / f"rpg-gate-w-s{seed}-abc-1" if lines is not None else None
    if run_dir is not None:
        run_dir.mkdir(parents=True)
        (run_dir / record.RECORD_NAME).write_bytes(b"".join(lines))
    record.keep(tmp_path / "runs", "w", [seed], tmp_path / "out", tmp_path / "docs")
    return record.status_of(tmp_path / "docs", "w", seed)


def test_a_whole_record_is_packed_byte_for_byte_under_its_world_and_seed(tmp_path):
    status = _kept(tmp_path, ROWS)
    packed = tmp_path / "out" / "w__s42.review_record.jsonl.gz"
    summed = status.pop("activity")
    assert summed["last_tick"] == 40 and summed["ticks"]["human"]
    assert status == {"state": "whole", "bytes": FIXTURE.stat().st_size, "packed_bytes": packed.stat().st_size}
    assert gzip.decompress(packed.read_bytes()) == FIXTURE.read_bytes()


def _footer(**change):
    return ROWS[:-1] + [json.dumps({**json.loads(ROWS[-1]), **change}).encode() + b"\n"]


@pytest.mark.parametrize("lines, state", [
    (_footer(reason="size_cap", dropped=3), "size_cap"),
    (ROWS[:50] + ROWS[51:], "gap"),
    (_footer(write_failures=1), "gap"),
    (ROWS[:-1], "cut"),
    (ROWS[:60] + [ROWS[60][:20]], "cut"),
])
def test_a_record_that_is_not_whole_says_why(tmp_path, lines, state):
    status = _kept(tmp_path, lines)
    assert status["state"] == state and status["detail"] and "activity" not in status


def test_a_lost_tick_with_an_unbroken_seq_is_a_gap(tmp_path):
    lines, shift = [], 0
    for row in map(json.loads, ROWS):
        if row["type"] == "tick" and row["t"] == 7:
            shift += 1
            continue
        lines.append(json.dumps({**row, "seq": row["seq"] - shift}).encode() + b"\n")
    assert _kept(tmp_path, lines) == {**record.status_of(tmp_path / "docs", "w", 42), "state": "gap", "detail": "tick 7 is missing"}


def test_a_run_without_the_file_is_listed_as_missing_and_fails_no_cell(tmp_path):
    assert _kept(tmp_path, None) == {"state": "missing"}
    cell = runs.cell_of(tmp_path / "docs", "w", 42, "abc")
    assert cell["review_record"] == {"state": "missing"}
    assert "- w: whole for 0 of 1 seeds; seed 42 missing" in record.report_lines([cell])
    assert not compare.repeat_differences({"cells": [{"world": "w", "seed": 42, "review_record": {"state": "whole", "packed_bytes": 1}}]},
                                          {"cells": [{"world": "w", "seed": 42, "review_record": {"state": "whole", "packed_bytes": 2}}]})


def test_a_copy_that_fails_is_a_state_and_does_not_raise(tmp_path):
    (tmp_path / "out").write_text("a file where the folder should be")
    status = _kept(tmp_path, ROWS)
    assert status["state"] == "copy_failed" and status["detail"]


def test_a_real_short_run_is_kept_whole(tmp_path, monkeypatch):
    from tools.test_architecture.rpg_gate_run import build_kernel

    monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    run_id = f"rpg-gate-crowded_frontier-s42-test-{tmp_path.name}"
    run_dir = Path("data") / "runs" / run_id
    try:
        kernel = build_kernel("crowded_frontier", 42, run_id)
        try:
            for _ in range(30):
                kernel.tick_once()
        finally:
            kernel.shutdown()
        shutil.move(str(run_dir), tmp_path / "runs" / run_id)  # so the search sees only this test's run
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)  # exactly this test's run, by id
    record.keep(tmp_path / "runs", "crowded_frontier", [42], tmp_path / "out", tmp_path / "docs")
    assert record.status_of(tmp_path / "docs", "crowded_frontier", 42)["state"] == "whole"
    rows = [json.loads(line) for line in gzip.decompress((tmp_path / "out" / record.record_name("crowded_frontier", 42)).read_bytes()).splitlines()]
    assert rows[0]["type"] == "header" and rows[-1]["type"] == "footer" and rows[-1]["t"] == 30


def test_the_workflows_command_packs_every_seed_of_a_shard(tmp_path):
    run_dir = tmp_path / "runs" / "rpg-gate-w-s43-abc-1"
    run_dir.mkdir(parents=True)
    (run_dir / record.RECORD_NAME).write_bytes(FIXTURE.read_bytes())
    assert runs.main(["keep-records", "--world", "w", "--seeds", "42 43", "--runs", str(tmp_path / "runs"),
                      "--out", str(tmp_path / "out"), "--docs", str(tmp_path / "docs")]) == 0
    assert [record.status_of(tmp_path / "docs", "w", seed)["state"] for seed in (42, 43)] == ["missing", "whole"]


@pytest.mark.parametrize("ticks, measured", [(40, True), (41, False)])
def test_the_cell_carries_the_activity_only_when_the_record_reaches_the_runs_end(tmp_path, ticks, measured):
    _kept(tmp_path, ROWS)
    doc = {"sha": "s", "status": "ok", "metrics": [{"ticks": ticks}]}
    (tmp_path / "docs" / "w__s42.json").write_text(json.dumps(doc), encoding="utf-8")
    cell = runs.cell_of(tmp_path / "docs", "w", 42, "s")
    assert ("activity" in cell) is measured and "activity" not in cell["review_record"]
