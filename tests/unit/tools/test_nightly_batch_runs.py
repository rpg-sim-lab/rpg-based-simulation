"""TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB: which runs count as a batch, the shard matrix, collecting one commit, the reference choice."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from tools.test_architecture import nightly_batch_runs as runs

ROOT = Path(__file__).resolve().parents[3]
SEEDS = [42, 43, 44, 45, 46, 47, 48, 49]


def _summary(run_id, alarm=False, compared=True, error=False):
    cell = {"world": "w", "seed": 42, **({"error": "x"} if error else {})}
    return {"run_id": run_id, "sha": f"sha{run_id}", "alarm": alarm, "compared": compared, "cells": [cell]}


class _Github:
    def __init__(self, *summaries, batch_ids=None):
        self.stored = {s["run_id"]: s for s in summaries}
        self.batch_ids = batch_ids if batch_ids is not None else sorted(self.stored, reverse=True)

    def batch_run_ids(self):
        return self.batch_ids

    def summary(self, run_id):
        if run_id not in self.stored:
            raise runs.LookupFailed(f"run {run_id}: expired")
        return self.stored[run_id]


def _ids(side):
    return [s["run_id"] for s in side]


def test_the_config_is_the_trials_matrix_and_the_harness_reads_it():
    from tools.test_architecture.rpg_gate_baseline import load_config

    config = load_config(ROOT / runs.CONFIG)
    assert list(config.seeds) == SEEDS and config.ticks == 7200
    assert set(config.worlds) == {"crowded_frontier", "frontier_living_world", "urban_political"}


def test_a_batch_is_the_schedule_on_main_or_an_accepted_dispatch():
    assert runs.is_batch("schedule", "main", False, SEEDS, SEEDS, True)
    assert not runs.is_batch("push", "branch", False, SEEDS, SEEDS, False)
    assert not runs.is_batch("workflow_dispatch", "main", False, [50], SEEDS, True)  # a repeat or a search run
    assert runs.is_batch("workflow_dispatch", "main", True, SEEDS, SEEDS, True)


@pytest.mark.parametrize("ref_name, seeds, on_main", [("branch", SEEDS, True), ("main", SEEDS[:4], True), ("main", SEEDS, False)])
def test_a_dispatch_is_refused_as_a_batch_off_main_or_with_other_seeds(ref_name, seeds, on_main):
    with pytest.raises(ValueError):
        runs.is_batch("workflow_dispatch", ref_name, True, seeds, SEEDS, on_main)


def test_the_shards_cover_every_cell_once():
    matrix = runs.shard_matrix(["a", "b", "c"], SEEDS)
    assert len(matrix) == 6
    cells = [(row["world"], int(seed)) for row in matrix for seed in row["seeds"].split()]
    assert sorted(cells) == sorted((w, s) for w in "abc" for s in SEEDS)
    assert len(runs.shard_matrix(["a"], [42])) == 1


def test_collect_reads_one_commit_and_marks_every_other_cell_not_measured(tmp_path):
    def doc(seed, sha, status="ok"):
        body = {"sha": sha, "status": status, "metrics": [{"people_deaths": 1}] if status == "ok" else [], "reason": "run_error", "error": "boom"}
        (tmp_path / f"w__s{seed}.json").write_text(json.dumps(body))

    doc(1, "asked")
    doc(2, "other")
    doc(3, "asked", "no-data")
    cells = runs.collect(tmp_path, ["w"], [1, 2, 3, 4], "asked", 7, False)["cells"]
    assert cells[0]["people_deaths"] == 1 and "error" not in cells[0]
    assert "other" in cells[1]["error"] and "boom" in cells[2]["error"] and "no document" in cells[3]["error"]
    assert not any("people_deaths" in cell for cell in cells[1:])


def test_last_good_skips_alarmed_unmeasured_and_uncompared_batches_and_itself():
    github = _Github(_summary(1), _summary(2, alarm=True), _summary(3, error=True), _summary(4, compared=False), _summary(5))
    assert _ids(runs.last_good(github, {}, current=5)) == [1]


def test_a_cleared_alarm_is_loaded_with_its_fresh_seed_run():
    github = _Github(_summary(1), _summary(2, alarm=True), _summary(9), batch_ids=[2, 1])
    assert _ids(runs.last_good(github, {2: 9}, current=3)) == [2, 9]


def test_the_baseline_list_is_loaded_as_one_side_and_an_unreadable_one_is_a_problem():
    github = _Github(_summary(1), _summary(2), batch_ids=[])
    settings = {"cleared_run_ids": {}, "baseline_run_ids": [1, 2]}
    found, problems = runs.find_references(github, settings, 3, [])
    assert _ids(found["baseline"]) == [1, 2] and not problems
    found, problems = runs.find_references(github, {**settings, "baseline_run_ids": [8]}, 3, [])
    assert "baseline" not in found and "expired" in problems[0]
    found, problems = runs.find_references(github, settings, 3, [2])
    assert list(found) == ["the given runs"] and _ids(found["the given runs"]) == [2]


def test_the_skip_rule_compares_with_the_newest_measured_batch_alarmed_or_not():
    assert runs.last_batch_sha(_Github(_summary(1), _summary(2, alarm=True), _summary(3, error=True))) == "sha2"
    assert runs.last_batch_sha(_Github()) is None


def test_the_workflow_has_no_push_trigger_and_no_temporary_override():
    text = (ROOT / ".github/workflows/nightly-batch.yml").read_text(encoding="utf-8")
    assert "push" not in yaml.safe_load(text)[True]  # yaml reads the key `on` as True
    assert "TEMP_" not in text


def test_a_batch_with_given_reference_runs_is_refused():
    args = runs.build_parser().parse_args(["plan", "--event", "workflow_dispatch", "--ref-name", "main", "--sha", "x", "--repo", "r",
                                           "--batch", "true", "--reference-run-ids", "5"])
    with pytest.raises(ValueError, match="reference_run_ids"):
        args.handler(args)


@pytest.mark.parametrize("ate, red", [(0, False), (1, True)])
def test_a_batch_whose_only_finding_is_a_new_pair_becomes_last_good(ate, red):
    def cells(pairs, eaten):
        return [{"world": "w", "seed": seed, "people_deaths": 1, "person_ticks": 10, "species": {}, "deaths": [], "person_pairs": pairs,
                 "person_ate_person": eaten, "hard_law": [], "final_hash": "h", "ticks_per_day": 100} for seed in (42, 43)]

    new = {**_summary(2), "cells": cells([["human/a", "orc/b", 1, "COMBAT", 5]], ate)}
    result = runs.compare.report([new], {"last good batch": [{**_summary(1), "cells": cells([], 0)}]})
    assert result["red"] is red and "human/a killed orc/b" in result["markdown"]
    new["alarm"] = result["alarm"]
    assert _ids(runs.last_good(_Github(new, _summary(1)), {}, 3)) == [1 if red else 2]
