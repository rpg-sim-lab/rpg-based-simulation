"""The behaviour kit end to end on a real temporary git repo with a fake process: stage order, the static stage's base-vs-head verdicts, cleanup by run id and exit codes."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import List

import pytest

from tools.agent_working_paths import AGENT_MONITORING
from tools.test_architecture.behaviour_kit import cli, preflight
from tools.test_architecture.behaviour_kit.model import NOT_AUTOMATED, STOP

FIX = Path(__file__).parent / "fixtures" / "behaviour_kit" / "q94_section1"
LOCK = '[[package]]\nname = "mypy"\nversion = "2.4.1"\n\n[[package]]\nname = "pytest"\nversion = "9.2.0"\n'
GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=GIT_ENV).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    for rel, text in {"uv.lock": LOCK, "src/a.py": "x = 1\n", "data/runs/keep/.keep": "", "tools/gate_checks/done_checker_static.py": "# stand-in\n"}.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text)
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "base")
    base = git(r, "rev-parse", "HEAD")
    (r / "src/a.py").write_text("x = 2\n")
    (r / "tests").mkdir()
    (r / "tests/t.py").write_text("y = 1\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "head")
    return r, base, git(r, "rev-parse", "HEAD")


class Fake:
    """Stands in for every child process the kit starts, by what the command is. Records the order and refuses overlap."""

    def __init__(self, head_ruff_extra=0, health_head="health_head.out", contracts_text=None, mypy_new_head="", crash=None, own_run="own-run-1", empty_label=None, mypy_raw="src/a.py:1: error: x  [assignment]\nFound 1 error in 1 file (checked 50 source files)\n", mypy_filter_text=None):
        self.calls: List[str] = []
        self.active = 0
        self.overlap = False
        self.cleanup_calls: List[List[str]] = []
        self.mypy_raw, self.mypy_filter_text = mypy_raw, mypy_filter_text
        self.head_ruff_extra, self.health_head, self.contracts_text, self.mypy_new_head, self.crash, self.own_run, self.empty_label = head_ruff_extra, health_head, contracts_text, mypy_new_head, crash, own_run, empty_label

    def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
        self.active += 1
        self.overlap = self.overlap or self.active > 1
        try:
            side = Path(cwd).name
            joined = " ".join(map(str, argv))
            tool = next((a for a in argv if a in ("ruff", "mypy", "mypy_baseline", "codebase.health", "codebase.structure.import_contracts")), joined[:40])
            self.calls.append(f"{side}:{tool}")
            if "--clean-data-runs" in argv:
                self.cleanup_calls.append(list(argv))
                target = Path(cwd) / "data" / "runs" / argv[argv.index("--path") + 1]
                if target.exists():
                    import shutil

                    shutil.rmtree(target)
                out.write_text("DELETED: x\n")
                return 0
            if self.crash and self.crash in joined:
                out.write_text("Traceback: boom\n")
                return 3
            if "ruff" in argv:
                text = (FIX / ("ruff_head.out" if side == "head" else "ruff_base.out")).read_text()
                if side == "head" and not self.head_ruff_extra:
                    text = (FIX / "ruff_base.out").read_text()
                out.write_text(text)
                return 1
            if "codebase.health" in argv:
                (Path(cwd) / "data" / "runs").mkdir(parents=True, exist_ok=True)
                if side == "head":
                    (Path(cwd) / "data" / "runs" / self.own_run).mkdir(exist_ok=True)
                out.write_text("" if self.empty_label == "health" else (FIX / (self.health_head if side == "head" else "health_base.out")).read_text())
                return 1
            if "mypy" in argv:
                out.write_text(self.mypy_raw)
                return 0 if self.mypy_raw.startswith("Success") else 1
            if "mypy_baseline" in argv:
                text = self.mypy_filter_text if self.mypy_filter_text is not None else (self.mypy_new_head if side == "head" else "")
                out.write_text(text)
                return min(len([ln for ln in text.splitlines() if ln.strip()]), 100)  # the real filter exits with the number of new errors
            if "codebase.structure.import_contracts" in argv:
                out.write_text(self.contracts_text if (side == "head" and self.contracts_text) else (FIX / "contracts.out").read_text())
                return 0
            raise AssertionError(f"unexpected command {joined}")
        finally:
            self.active -= 1


def make_deps(fake, versions=None, gate_rc=0, forbidden=()):
    versions = versions or {"mypy": "2.4.1", "pytest": "9.2.0", "ruff": "0.9.0", "mypy-baseline": "0.7.4"}

    gate_calls = []

    def capture(argv, cwd=None):
        argv = list(argv)
        if argv[:1] == ["bash"]:
            if isinstance(gate_rc, (list, tuple)):  # one rc per call; the last repeats
                gate_calls.append(1)
                return gate_rc[min(len(gate_calls), len(gate_rc)) - 1], ""
            return gate_rc, ""
        if len(argv) > 3 and argv[1:3] == ["-I", "-B"]:
            return 0, json.dumps(versions) + "\n"
        p = subprocess.run(argv, cwd=str(cwd) if cwd else None, capture_output=True, text=True, env=GIT_ENV)
        return p.returncode, p.stdout + p.stderr

    from datetime import datetime, timezone

    return cli.Deps(process=fake, capture=capture, device_of=lambda p: 7 if str(p) != "/" else 1, now=lambda: datetime(2026, 12, 18, 3, 0, 0, tzinfo=timezone.utc), forbidden_roots=forbidden)


def config_with_stages(tmp_path, stages):
    """The default config with its stage list replaced: these tests are about the static stage, the tests stage has its own file."""
    text = cli.config_mod.DEFAULT_CONFIG.read_text(encoding="utf-8")
    new = text.replace("stages: [static, cells, tests, simq]", f"stages: [{', '.join(stages)}]")
    assert new != text or list(stages) == ["static", "cells", "tests", "simq"]
    path = tmp_path / "kit_config.yaml"
    path.write_text(new, encoding="utf-8")
    return path


def run(repo_triplet, tmp_path, fake=None, extra=(), stages=("static", "simq"), **kw):
    r, base, head = repo_triplet
    fake = fake or Fake()
    out = tmp_path / "out"
    extra = (*extra, "--config", str(config_with_stages(tmp_path, stages)))
    args = ["run", "--base", base, "--head", head, "--out", str(out), "--work-root", str(tmp_path / "work"), "--host-gate", "/host/gate.sh", "--repo", str(r), "--python", "/venv/bin/python", *extra]
    code = cli.main(args, make_deps(fake, **kw))
    return code, fake, out, json.loads((out / "report.json").read_text()) if (out / "report.json").exists() else None


def test_a_head_with_new_findings_exits_1_and_lists_what_base_lacks(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(head_ruff_extra=1))
    assert code == 1 and rep["exit_code"] == 1
    findings = [f.removeprefix("static: ") for f in rep["findings"]]  # the report prefixes each finding with its stage
    kinds = {f.split(":")[0] for f in findings}
    assert {"ruff", "code health"} <= kinds and sum(f.startswith("code health") for f in findings) == 4  # q94's four new blocking violations
    assert sum(f.startswith("ruff") for f in findings) >= 20
    assert (out / "report.md").exists() and "## FINDINGS" in (out / "report.md").read_text()


def test_a_head_that_matches_base_exits_0(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out"))
    assert code == 0 and rep["findings"] == [] and rep["stops"] == []
    assert [s["status"] for s in rep["stages"]] == ["PASS", NOT_AUTOMATED]
    assert len(rep["hand_steps"]) == 1 and all(h.startswith("not yet automated: hand step") for h in rep["hand_steps"])


def test_new_mypy_errors_on_head_are_findings(repo, tmp_path):
    rows = (FIX / "mypy_with_new.out").read_text().splitlines()[:3]
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out", mypy_new_head="\n".join(rows) + "\n"))
    assert code == 1 and sum(f.startswith("static: mypy: ") for f in rep["findings"]) == 3


def test_more_broken_import_contracts_on_head_than_on_base_is_a_finding(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out", contracts_text="**Import contracts (blocking):** 16 kept, 1 broken\n"))
    assert code == 1 and rep["findings"] == ["static: import contracts: 1 broken on head, 0 on base"]


def test_stages_run_strictly_in_series_in_config_order(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out"))
    assert not fake.overlap
    static_calls = [c for c in fake.calls if "--clean" not in c]
    # per side: ruff, health, mypy (raw then filter), contracts; base before head
    first_head = next(i for i, c in enumerate(static_calls) if c.startswith("head:"))
    assert all(c.startswith("base:") for c in static_calls[:first_head]) and all(c.startswith("head:") for c in static_calls[first_head:])
    assert [s["name"] for s in rep["stages"]] == ["static", "simq"]


def test_a_command_with_an_empty_out_is_a_stop_not_a_pass(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(empty_label="health"))
    assert code == 2 and any("health_base" in s and "empty .out" in s for s in rep["stops"])
    assert rep["stages"][0]["status"] == STOP


def test_a_crashed_tool_is_a_stop_and_later_stages_report_without_running(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(crash="codebase.structure"), stages=("static", "cells", "simq"))
    assert code == 2 and any("contracts_base" in s for s in rep["stops"])


def test_a_version_mismatch_is_a_stop_before_any_stage_runs(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, versions={"mypy": "2.5.0", "pytest": "9.2.0"})
    assert code == 2 and any("mypy 2.5.0 installed but uv.lock" in s for s in rep["stops"]) and fake.calls == []


def test_a_busy_host_exits_9_and_runs_nothing(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, gate_rc=9)
    assert code == 9 and fake.calls == [] and "busy_gate rc 9" in rep["stops"][0]
    assert not (tmp_path / "work").exists()


def test_a_host_that_becomes_busy_between_commands_exits_9_and_stops_the_rest(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, gate_rc=[0, 0, 0, 9])  # preflight, then before ruff_base and health_base, busy before mypy_base
    assert code == 9 and any("became busy" in s and "mypy_base" in s for s in rep["stops"])
    assert not any("mypy" in str(c) for c in fake.calls)


def test_a_failed_host_gate_that_is_not_busy_is_a_stop(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, gate_rc=1)
    assert code == 2 and fake.calls == []


def test_an_unresolvable_sha_is_a_stop(repo, tmp_path):
    r, base, head = repo
    code, fake, out, rep = run((r, base, "f" * 40), tmp_path)
    assert code == 2 and any("does not resolve" in s for s in rep["stops"])


def test_a_dirty_repo_checkout_is_a_stop(repo, tmp_path):
    (repo[0] / "stray.txt").write_text("x")
    code, fake, out, rep = run(repo, tmp_path)
    assert code == 2 and any("not clean before" in s for s in rep["stops"]) and fake.calls == []


def test_flags_are_refused_before_anything_runs(repo, tmp_path, capsys):
    r, base, head = repo
    for bad in (["--base", "abc"], ["--work-root", "/tmp/kit"]):
        args = ["run", "--base", base, "--head", head, "--out", str(tmp_path / "o2"), "--work-root", str(tmp_path / "w"), "--host-gate", "g", "--repo", str(r)]
        for i in range(0, len(bad), 2):
            args[args.index(bad[i]) + 1] = bad[i + 1]
        fake = Fake()
        assert cli.main(args, make_deps(fake, forbidden=preflight.FORBIDDEN_ROOTS)) == 2 and fake.calls == []
    assert "behaviour_kit:" in capsys.readouterr().err


def test_the_host_gate_flag_is_required_and_a_non_empty_out_dir_is_refused(repo, tmp_path, monkeypatch):
    r, base, head = repo
    monkeypatch.delenv(cli.ENV_HOST_GATE, raising=False)
    args = ["run", "--base", base, "--head", head, "--out", str(tmp_path / "o"), "--work-root", str(tmp_path / "w"), "--repo", str(r), "--host-gate", ""]
    assert cli.main(args, make_deps(Fake())) == 2
    (tmp_path / "o").mkdir()
    (tmp_path / "o" / "x").write_text("x")
    args[-1] = "g"
    assert cli.main(args, make_deps(Fake())) == 2


# ------------------------------------------------------------------------------------------------------------------------------ cleanup (AC3)
def test_only_the_runs_own_ids_are_removed_and_the_removed_list_is_in_the_report(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out", own_run="own-run-1"))
    assert len(fake.cleanup_calls) == 1 and fake.cleanup_calls[0][-1] == "own-run-1"  # not 'keep', which the checkout already held
    assert rep["cleanup"]["data_runs"] == ["head/data/runs/own-run-1"]
    assert any(p.endswith("/head") for p in rep["cleanup"]["worktrees"]) and any(p.endswith("/base") for p in rep["cleanup"]["worktrees"])
    assert "head/data/runs/own-run-1" in (out / "report.md").read_text()


def test_the_worktrees_and_the_mypy_caches_are_gone_afterwards(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out"))
    assert not any((tmp_path / "work").glob("*/*")) and not list(out.glob("mypy_cache_*"))
    assert "kit-" not in git(repo[0], "worktree", "list")
    assert git(repo[0], "status", "--porcelain") == ""


def test_a_run_that_leaves_the_checkout_dirty_is_a_stop(repo, tmp_path):
    r, base, head = repo

    class Dirtier(Fake):
        def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
            (r / "leak.txt").write_text("x")
            return super().__call__(argv, cwd, env, out, stdin, timeout)

    code, fake, out, rep = run(repo, tmp_path, Dirtier(health_head="health_base.out"))
    assert code == 2 and any("the repo checkout: status changed" in s for s in rep["stops"])
    (r / "leak.txt").unlink()


# ------------------------------------------------------------------------------------------------------------------------------ rerun rule
def test_the_previous_report_adds_a_report_only_rerun_verdict(repo, tmp_path):
    r, base, head = repo
    prev = tmp_path / "prev.json"
    prev.write_text(json.dumps({"header": {"base": base, "head": base}}))
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out"), extra=["--previous-report", str(prev)])
    assert code == 0 and rep["rerun"]["needed"] is True and "head changed" in rep["rerun"]["reasons"][0]  # src/a.py changed between base and head


# ------------------------------------------------------------------------------------------------------------------------------ review 7839728619 (blocking 1-5, items 6 and 8)
def test_two_or_more_new_mypy_errors_are_findings_not_a_stop(repo, tmp_path):
    """mypy_baseline filter exits with the number of new errors: rc 3 with 3 rows is FINDINGS, not 'did not finish'."""
    rows = (FIX / "mypy_with_new.out").read_text().splitlines()[:3]
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out", mypy_new_head="\n".join(rows) + "\n"))
    assert code == 1 and rep["stops"] == [] and sum(f.startswith("static: mypy: ") for f in rep["findings"]) == 3


def test_an_invalid_baseline_is_a_stop(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(mypy_filter_text="invalid baseline: cannot parse line 3\n"))
    assert code == 2 and any("invalid baseline" in s for s in rep["stops"])


def test_an_empty_mypy_output_is_a_stop_even_when_rc_is_1(repo, tmp_path):
    """The 'mypy 0 was empty' failure: no summary line from mypy itself means the run did not finish."""
    code, fake, out, rep = run(repo, tmp_path, Fake(mypy_raw=""))
    assert code == 2 and any("no summary line" in s for s in rep["stops"])


def test_a_git_failure_mid_run_is_a_stop_with_a_report_not_a_bare_exit_1(repo, tmp_path):
    r, base, head = repo
    fake = Fake(health_head="health_base.out")
    deps = make_deps(fake)
    real = deps.capture

    def failing(argv, cwd=None):
        if list(argv)[3:5] == ["worktree", "add"] and str(list(argv)[-2]).endswith("head"):
            return 128, "fatal: boom"
        return real(argv, cwd)

    deps.capture = failing
    out = tmp_path / "out"
    code = cli.main(["run", "--base", base, "--head", head, "--out", str(out), "--work-root", str(tmp_path / "work"), "--host-gate", "/h", "--repo", str(r), "--python", "/venv/bin/python"], deps)
    rep = json.loads((out / "report.json").read_text())
    assert code == 2 and any("the run crashed" in s and "boom" in s for s in rep["stops"])
    assert not any((tmp_path / "work").glob("*/*"))  # the base worktree that did get made is removed


def test_an_unexpected_error_before_the_report_exists_exits_2_not_1(repo, tmp_path, capsys):
    r, base, head = repo
    deps = make_deps(Fake())
    deps.now = lambda: (_ for _ in ()).throw(RuntimeError("clock"))
    args = ["run", "--base", base, "--head", head, "--out", str(tmp_path / "o"), "--work-root", str(tmp_path / "w"), "--host-gate", "/h", "--repo", str(r)]
    assert cli.main(args, deps) == 2 and "crashed" in capsys.readouterr().err


def test_a_stop_skips_every_later_stage_and_the_report_names_the_stage_that_stopped(repo, tmp_path, monkeypatch):
    ran: List[str] = []

    class Later:
        name = "cells"

        def run(self, ctx):
            ran.append("cells")
            from tools.test_architecture.behaviour_kit.model import StageResult
            return StageResult("cells")

    real = cli.registry
    monkeypatch.setattr(cli, "registry", lambda: {**real(), "cells": Later()})
    code, fake, out, rep = run(repo, tmp_path, Fake(crash="codebase.structure"), stages=("static", "cells", "simq"))
    assert code == 2 and ran == []
    skipped = {s["name"]: s for s in rep["stages"] if s["status"] == "NOT_RUN"}
    assert set(skipped) == {"cells", "simq"} and all("stage static STOPped" in " ".join(s["notes"]) for s in skipped.values())


def test_the_removed_caches_are_in_the_report(repo, tmp_path):
    code, fake, out, rep = run(repo, tmp_path, Fake(health_head="health_base.out"))
    assert len(rep["cleanup"]["caches"]) == 2 and all("mypy_cache_" in c for c in rep["cleanup"]["caches"])


def test_other_sessions_writes_do_not_stop_the_kit_but_a_stray_file_does(repo, tmp_path):
    """Monitoring shards and data/runs in the user's checkout are other sessions' writes; any other change is not."""
    r, base, head = repo

    class Neighbour(Fake):
        def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
            (r / "data" / "runs" / "someone-elses").mkdir(parents=True, exist_ok=True)
            (r / "data" / "runs" / "someone-elses" / "f").write_text("x")
            return super().__call__(argv, cwd, env, out, stdin, timeout)

    shard_dir = r / AGENT_MONITORING / "data"
    shard_dir.mkdir(parents=True)
    (shard_dir / "shard.jsonl").write_text("{}\n")
    code, fake, out, rep = run(repo, tmp_path, Neighbour(health_head="health_base.out"))
    assert code == 0 and rep["stops"] == []
