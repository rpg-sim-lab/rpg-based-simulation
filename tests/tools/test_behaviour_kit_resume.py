"""Restarting a stopped kit in its own ``--out``, through the CLI: what is reused, what runs again, what is refused and that nothing is deleted."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

import pytest

from tests.tools.test_behaviour_kit_run import config_with_stages, git, make_deps, repo  # noqa: F401 - `repo` is a fixture
from tools.test_architecture.behaviour_kit import cli, resume

CELLS = 3 * 3 * 2 + 3  # the default matrix: worlds x seeds on base and head, plus one twin per world
BUSY_AFTER_THREE_CELLS = [0, 0, 0, 0, 9]  # the preflight gate, then one gate before each cell


class Probe:
    """Stands in for ``cell_probe``. ``fail_on`` writes a complete json and then dies without its summary line."""

    def __init__(self, fail_on: str = "") -> None:
        self.fail_on = fail_on
        self.ran: List[str] = []

    def __call__(self, argv, cwd, env, out, stdin=None, timeout=0) -> int:
        world, seed, path = argv[3], argv[4], Path(argv[6])
        self.ran.append(path.stem)
        doc = {"schema": 1, "params_sha": argv[argv.index("--params-sha") + 1], "final_hash": f"f-{world}-{seed}", "blind": [], "exempt": [],
               "spies": {"state_hash": {"records": {"every": 100, "hashes": [[100, f"h-{world}-{seed}"]]}}}}
        if "--cause-record" in argv:  # the real probe tallies the record into the json; no death happened here
            doc["cause_record"] = {"deaths": {"total": 0, "by_cause": {}, "by_victim": {}, "by_killer": {}, "rows": []}}
        path.write_text(json.dumps(doc), encoding="utf-8")
        if self.fail_on and path.stem == self.fail_on:
            out.write_text("Traceback\n", encoding="utf-8")
            return 1
        out.write_text(f"cell_probe: ok world={world} seed={seed}\n", encoding="utf-8")
        return 0


def kit(repo_triplet, tmp_path, probe, out="out", stages=("cells",), base=None, head=None, kit_head=None, gate_rc=0):
    r, repo_base, repo_head = repo_triplet
    deps = make_deps(probe, gate_rc=gate_rc)
    if kit_head:
        real = deps.capture
        deps.capture = lambda argv, cwd=None: (0, kit_head + "\n") if list(argv)[2:] == [str(resume.KIT_ROOT), "rev-parse", "HEAD"] else real(argv, cwd)
    args = ["run", "--base", base or repo_base, "--head", head or repo_head, "--out", str(tmp_path / out), "--work-root", str(tmp_path / "work"),
            "--host-gate", "/host/gate.sh", "--repo", str(r), "--python", "/venv/bin/python", "--config", str(config_with_stages(tmp_path, stages))]
    return cli.main(args, deps)


def report(tmp_path, out="out"):
    return json.loads((tmp_path / out / "report.json").read_text(encoding="utf-8"))


def verdicts(rep):
    stage = rep["stages"][0]
    return stage["status"], stage["stops"], stage["findings"], [n for n in stage["notes"] if not n.startswith("resumed cells")]


def test_a_run_stopped_by_a_busy_host_resumes_exactly_its_finished_cells(repo, tmp_path):
    first = Probe()
    assert kit(repo, tmp_path, first, gate_rc=BUSY_AFTER_THREE_CELLS) == 9 and len(first.ran) == 3
    first_report = (tmp_path / "out" / "report.json").read_text(encoding="utf-8")

    second = Probe()
    assert kit(repo, tmp_path, second) == 0
    assert kit(repo, tmp_path, Probe(), out="whole") == 0  # the uninterrupted run to compare with

    rep = report(tmp_path)
    assert len(second.ran) == CELLS - 3 and not set(first.ran) & set(second.ran)
    assert verdicts(rep) == verdicts(report(tmp_path, "whole"))
    resumed = next(n for n in rep["stages"][0]["notes"] if n.startswith("resumed cells"))
    assert resumed.split(": ", 1)[1].split(", ") == first.ran
    assert rep["header"]["attempt"] == 2 and "- resumed attempt 2" in (tmp_path / "out" / "report.md").read_text(encoding="utf-8")
    assert "resumed attempt" not in (tmp_path / "whole" / "report.md").read_text(encoding="utf-8")
    moved = tmp_path / "out" / "attempt_1"
    assert (moved / "report.json").read_text(encoding="utf-8") == first_report and (moved / f"{first.ran[0]}.out").is_file()


def test_a_cell_that_stopped_and_a_truncated_cell_json_run_again(repo, tmp_path):
    stopped = "cells_base_crowded_frontier_s456"
    first = Probe(fail_on=stopped)
    assert kit(repo, tmp_path, first) == 2 and first.ran[-1] == stopped
    truncated = tmp_path / "out" / "cells" / f"{first.ran[0]}.json"
    half = truncated.read_text(encoding="utf-8")[:20]
    truncated.write_text(half, encoding="utf-8")

    second = Probe()
    assert kit(repo, tmp_path, second) == 0
    assert set(second.ran) & set(first.ran) == {first.ran[0], stopped} and len(second.ran) == CELLS - 1
    assert (tmp_path / "out" / "attempt_1" / "cells" / f"{stopped}.json").is_file() and (tmp_path / "out" / "attempt_1" / "cells" / truncated.name).read_text(encoding="utf-8") == half


@pytest.mark.parametrize("change, needle", [
    ({"base": "1" * 40}, "base (recorded"),
    ({"head": "2" * 40}, "head (recorded"),
    ({"stages": ("cells", "simq")}, "config_sha256 (recorded"),
    ({"kit_head": "3" * 40}, "kit_head (recorded"),
])
def test_an_earlier_attempt_of_another_job_is_refused_and_left_alone(repo, tmp_path, capsys, change, needle):
    assert kit(repo, tmp_path, Probe(), gate_rc=BUSY_AFTER_THREE_CELLS) == 9
    before = {p.relative_to(tmp_path).as_posix(): p.read_bytes() for p in (tmp_path / "out").rglob("*") if p.is_file()}
    probe = Probe()
    assert kit(repo, tmp_path, probe, **change) == 2 and probe.ran == []
    assert needle in capsys.readouterr().err
    assert {p.relative_to(tmp_path).as_posix(): p.read_bytes() for p in (tmp_path / "out").rglob("*") if p.is_file()} == before


def test_a_non_empty_directory_with_no_record_is_refused(repo, tmp_path, capsys):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "someone.txt").write_text("x", encoding="utf-8")
    probe = Probe()
    assert kit(repo, tmp_path, probe) == 2 and probe.ran == []
    assert "no readable attempt.json" in capsys.readouterr().err and [p.name for p in (tmp_path / "out").iterdir()] == ["someone.txt"]
