"""TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB: which runs count as a batch, the job matrix, collecting one commit, the reference choice."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from tools.test_architecture import nightly_batch_runs as runs

ROOT = Path(__file__).resolve().parents[3]
SEEDS = [42, 43]
CELLS = {("w", 42)}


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


def test_the_config_is_twelve_worlds_on_two_seeds_and_the_harness_reads_it():
    from tools.test_architecture.rpg_gate_baseline import load_config

    config = load_config(ROOT / runs.CONFIG)
    assert list(config.seeds) == SEEDS and config.ticks == 7200
    assert len(set(config.worlds)) == 12 and "wilderness_survival" not in config.worlds
    assert set(runs.load_settings(ROOT / runs.CONFIG)["known_losses"]) <= set(config.worlds)


def test_a_batch_is_the_schedule_on_main_or_an_accepted_dispatch():
    assert runs.is_batch("schedule", "main", False, SEEDS, SEEDS, True)
    assert not runs.is_batch("push", "branch", False, SEEDS, SEEDS, False)
    assert not runs.is_batch("workflow_dispatch", "main", False, [50], SEEDS, True)  # a repeat or a search run
    assert runs.is_batch("workflow_dispatch", "main", True, SEEDS, SEEDS, True)


@pytest.mark.parametrize("ref_name, seeds, on_main", [("branch", SEEDS, True), ("main", SEEDS[:1], True), ("main", SEEDS, False)])
def test_a_dispatch_is_refused_as_a_batch_off_main_or_with_other_seeds(ref_name, seeds, on_main):
    with pytest.raises(ValueError):
        runs.is_batch("workflow_dispatch", ref_name, True, seeds, SEEDS, on_main)


def test_every_job_is_one_world_with_both_seeds_so_no_worker_is_idle():
    settings = runs.load_settings(ROOT / runs.CONFIG)
    matrix = runs.shard_matrix(settings["worlds"], settings["seeds"])
    assert [row["world"] for row in matrix] == settings["worlds"]
    assert all(row["seeds"].split() == ["42", "43"] for row in matrix)


def test_collect_reads_one_commit_and_tells_a_crash_from_a_cell_that_did_not_run(tmp_path):
    def doc(seed, sha, status="ok"):
        body = {"sha": sha, "status": status, "metrics": [{"people_deaths": 1}] if status == "ok" else [], "reason": "run_error", "error": "boom"}
        (tmp_path / f"w__s{seed}.json").write_text(json.dumps(body))

    doc(1, "asked")
    doc(2, "other")
    doc(3, "asked", "no-data")
    (tmp_path / "w__s3.json.cost.json").write_text(json.dumps({"wall_seconds": 12.5}))
    cells = runs.collect(tmp_path, ["w"], [1, 2, 3, 4], "asked", 7, False)["cells"]
    assert cells[0]["people_deaths"] == 1 and "error" not in cells[0]
    assert "other" in cells[1]["error"] and "boom" in cells[2]["error"] and "no document" in cells[3]["error"]
    assert not any("people_deaths" in cell for cell in cells[1:])
    assert cells[2]["crashed"] == "run_error" and cells[2]["wall_seconds"] == 12.5
    assert "crashed" not in cells[1] and "crashed" not in cells[3]


def test_last_good_skips_alarmed_unmeasured_and_uncompared_batches_and_itself():
    github = _Github(_summary(1), _summary(2, alarm=True), _summary(3, error=True), _summary(4, compared=False), _summary(5))
    assert _ids(runs.last_good(github, CELLS, current=5)) == [1]


def test_a_batch_of_another_world_or_seed_set_is_never_the_comparison():
    old = {**_summary(1), "cells": [{"world": "w", "seed": seed} for seed in (42, 43)]}
    assert runs.last_good(_Github(old), CELLS, current=2) is None
    assert runs.last_batch_sha(_Github(old), CELLS) is None
    found, problems = runs.find_references(_Github(old), CELLS, 2, [])
    assert found == {} and problems == []


def test_given_runs_replace_the_last_good_batch_and_an_unreadable_one_is_a_problem():
    github = _Github(_summary(1), _summary(2))
    found, problems = runs.find_references(github, CELLS, 3, [1])
    assert list(found) == ["the given runs"] and _ids(found["the given runs"]) == [1] and not problems
    found, problems = runs.find_references(github, CELLS, 3, [8])
    assert found == {} and "expired" in problems[0]


def test_the_skip_rule_compares_with_the_newest_measured_batch_alarmed_or_not():
    assert runs.last_batch_sha(_Github(_summary(1), _summary(2, alarm=True), _summary(3, error=True)), CELLS) == "sha2"
    assert runs.last_batch_sha(_Github(), CELLS) is None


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
        checks = {"hard_rules": {rule: {"count": 0, "examples": []} for rule in ("V1", "V2", "V6", "V8")}, "repeated_moves": {"count": 0, "examples": []},
                  "quests": {"created": 0, "taken": 0, "finished": 0},
                  "state_digests": {"terrain": "t"}, "hash_seed": "0", "wall_seconds": 3.0, "compute_seconds": 1.0, "ticks": 10}
        return [{**checks, "world": "w", "seed": seed, "people_deaths": 1, "person_ticks": 10, "species": {}, "deaths": [], "person_pairs": pairs,
                 "person_ate_person": eaten, "hard_law": [], "final_hash": "h", "ticks_per_day": 100} for seed in (42, 43)]

    new = {**_summary(2), "cells": cells([["human/a", "orc/b", 1, "COMBAT", 5]], ate)}
    new["hash_pair"] = {**new["cells"][0], "hash_seed": "1"}
    result = runs.compare.report([new], {"last good batch": [{**_summary(1), "cells": cells([], 0)}]})
    assert result["red"] is red and "human/a killed orc/b" in result["markdown"]
    new["alarm"] = result["alarm"]
    old = {**_summary(1), "cells": cells([], 0)}
    assert _ids(runs.last_good(_Github(new, old), {("w", 42), ("w", 43)}, 3)) == [1 if red else 2]
