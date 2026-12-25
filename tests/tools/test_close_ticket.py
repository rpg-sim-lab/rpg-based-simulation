"""TCK-20261220-CLOSE-TICKET-ONE-COMMAND: one command runs a hand close's five tools and prints one verdict."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.agent_working_paths import STORED_ARTIFACTS, TICKETS
from tools.gate_checks import close_ticket as ct

TICKET = "TCK-20990101-EXAMPLE"
OK = {
    ct.RECORD: (0, "DONE: recorded 1 run\n"),
    ct.FRONTMATTER: (0, "OK: 1 file(s) checked\n"),
    ct.REVIEW: (0, "DONE: recorded Review:ok\n"),
    ct.DONE_CHECK: (0, "[finalize] ticket_finalized: PASS\nRESULT: PASS for x\n"),
    ct.MECHANISM: (0, "Changed-code-entry-drift check: 0 drift finding(s), 0 implemented_by replacement(s)\n"),
    ct.DOCS: (0, 'MARKER:{"required": [], "candidate": [{"path": "docs/a.md"}]}\n'),
}


class FakeRunner:
    def __init__(self, results: dict | None = None) -> None:
        self.results = {**OK, **(results or {})}
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        result = self.results[args[0]]
        if isinstance(result, BaseException):
            raise result
        return subprocess.CompletedProcess(args, result[0], result[1], "")


FRONT = ("---\nstatus: historical\nlayer: ai\nauthority: P1\naudience: agent\nticket_id: " + TICKET
         + "\nphase: done\ndate: 2099-01-01\ntags: []\n")


def _tree(root: Path, tier: str = "hotfix", ticket_front: str = FRONT) -> Path:
    ticket = root / TICKETS / "done" / f"{TICKET}.md"
    ticket.parent.mkdir(parents=True, exist_ok=True)
    ticket.write_text(f"{ticket_front}---\n\n# {TICKET}\n\n## Tier\n{tier}\n", encoding="utf-8")
    return root


@pytest.fixture(autouse=True)
def _root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every close here looks for the ticket under a temporary root, not the checkout."""
    root = _tree(tmp_path / "default")
    (root / STORED_ARTIFACTS / TICKET).mkdir(parents=True)
    monkeypatch.setattr(ct.close_ticket, "__defaults__", (ct.run_tool, ct.has_hand_run, root))


def _close(runner: FakeRunner, *, recorded: bool = False, record_args=("--tier", "standard"), review_ref=None):
    steps = ct.close_ticket(TICKET, list(record_args), review_ref, "abc123", runner=runner, recorded=lambda _: recorded)
    return steps, {s.name: s.status for s in steps}


def test_all_steps_pass_and_the_recorder_gets_the_unowned_arguments() -> None:
    runner = FakeRunner()
    steps, statuses = _close(runner, review_ref="12#34")
    assert set(statuses.values()) == {"PASS"}
    assert runner.calls[0] == [ct.RECORD, "--ticket-id", TICKET, "--tier", "standard"]
    assert runner.calls[1] == [ct.REVIEW, "--ticket-id", TICKET, "--review-ref", "12#34"]
    assert ct.render(TICKET, steps).endswith(f"VERDICT: PASS for {TICKET}")


def test_a_recorded_ticket_is_not_recorded_twice() -> None:
    runner = FakeRunner()
    _, statuses = _close(runner, recorded=True)
    assert statuses["record closure"] == "SKIP"
    assert statuses["record review"] == "SKIP"
    assert ct.RECORD not in [c[0] for c in runner.calls]


def test_arguments_ignored_for_a_recorded_ticket_are_named() -> None:
    steps, _ = _close(FakeRunner(), recorded=True, record_args=("--reveiw-ref", "12#34"))
    assert "ignored arguments: --reveiw-ref 12#34" in ct.render(TICKET, steps)


def test_no_run_and_no_recorder_arguments_fails() -> None:
    _, statuses = _close(FakeRunner(), record_args=())
    assert statuses["record closure"] == "FAIL"


def test_a_failing_blocking_check_fails_and_every_step_still_runs() -> None:
    runner = FakeRunner({ct.DONE_CHECK: (1, "working_log: FAIL\nRESULT: FAIL for x\n")})
    steps, statuses = _close(runner)
    assert statuses["done-checker"] == "FAIL"
    assert statuses["docs search"] == "PASS"
    text = ct.render(TICKET, steps)
    assert "working_log: FAIL" in text and text.endswith(f"VERDICT: FAIL for {TICKET}")


def test_report_only_findings_warn_and_pass() -> None:
    runner = FakeRunner({
        ct.DONE_CHECK: (0, "[advisory] test_plan_proof_fields: WARN - x\nRESULT: PASS for x\n"),
        ct.MECHANISM: (0, "check: 2 drift finding(s), 0 implemented_by replacement(s)\n"),
        ct.DOCS: (0, 'MARKER:{"required": [{"path": "docs/b.md"}], "candidate": []}\n'),
    })
    steps, statuses = _close(runner)
    assert [statuses[n] for n in ("done-checker", "mechanism registry", "docs search")] == ["WARN"] * 3
    text = ct.render(TICKET, steps)
    assert "required: docs/b.md" in text and "MARKER:" not in text
    assert text.endswith(f"VERDICT: PASS for {TICKET}")


@pytest.mark.parametrize("tool,result", [
    (ct.DOCS, (1, "Traceback (most recent call last):\n")),
    (ct.DOCS, (0, "nothing useful\n")),
    (ct.MECHANISM, (1, "Traceback\n")),
    (ct.MECHANISM, subprocess.TimeoutExpired("x", 1)),
    (ct.DONE_CHECK, OSError("no such file")),
    (ct.DONE_CHECK, (0, "Traceback\n")),
    (ct.RECORD, (1, "ERROR: refused\n")),
    (ct.REVIEW, (1, "ERROR: comment 34 does not exist\n")),
])
def test_a_crashing_or_refusing_tool_is_reported_as_fail(tool, result) -> None:
    steps, statuses = _close(FakeRunner({tool: result}), review_ref="12#34")
    assert "FAIL" in statuses.values()
    assert ct.render(TICKET, steps).endswith(f"VERDICT: FAIL for {TICKET}")


def test_a_review_already_recorded_is_not_a_failure() -> None:
    runner = FakeRunner({ct.REVIEW: (1, f"ERROR: {TICKET} already has a Review recorded as ok; nothing was written.\n")})
    _, statuses = _close(runner, review_ref="12#34")
    assert statuses["record review"] == "PASS"


@pytest.mark.parametrize("script,flags", [
    (ct.RECORD, ["--ticket-id"]),
    (ct.FRONTMATTER, ["--content-type"]),
    (ct.REVIEW, ["--ticket-id", "--review-ref"]),
    (ct.DONE_CHECK, ["--ticket-id"]),
    (ct.MECHANISM, ["--ticket-id"]),
    (ct.DOCS, ["--start-sha"]),
])
def test_each_called_tool_still_accepts_the_flags_used(script: str, flags: list[str]) -> None:
    done = ct.run_tool([script, "--help"])
    assert done.returncode == 0, done.stderr[-1000:]
    assert all(flag in done.stdout for flag in flags)
    assert (Path(ct.__file__).resolve().parents[2] / script).is_file()


def test_it_runs_as_a_script_when_another_validate_package_is_on_the_path(tmp_path: Path) -> None:
    (tmp_path / "validate").mkdir()
    (tmp_path / "validate" / "__init__.py").write_text("", encoding="utf-8")
    script = Path(ct.__file__).resolve()
    done = subprocess.run([sys.executable, "-B", str(script), "--help"], capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONPATH": str(tmp_path)})
    assert done.returncode == 0, done.stderr[-1000:]


class RealFrontmatter(FakeRunner):
    """Fake tools, real validator."""

    def __call__(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        return ct.run_tool(args) if args[0] == ct.FRONTMATTER else super().__call__(args)


def _front(root: Path) -> dict:
    steps = ct.close_ticket(TICKET, [], None, "abc123", runner=RealFrontmatter(), recorded=lambda _: True, root=root)
    return {s.name: s.status for s in steps}


def test_bad_ticket_frontmatter_fails(tmp_path: Path) -> None:
    root = _tree(tmp_path, ticket_front=FRONT.replace("layer: ai\n", ""))
    assert _front(root)["frontmatter ticket"] == "FAIL"


@pytest.mark.parametrize("artifact_type,expected", [("artifact_type: plan\n", "PASS"), ("", "FAIL")])
def test_artifact_frontmatter_is_checked(tmp_path: Path, artifact_type: str, expected: str) -> None:
    root = _tree(tmp_path, tier="standard")
    folder = root / STORED_ARTIFACTS / TICKET
    folder.mkdir(parents=True)
    (folder / "plan.md").write_text(
        f"---\nstatus: historical\nlayer: ai\nauthority: P2\naudience: agent\nticket_id: {TICKET}\n"
        f"{artifact_type}---\n\n# plan\n", encoding="utf-8")
    statuses = _front(root)
    assert statuses["frontmatter artifacts"] == expected
    assert statuses["frontmatter ticket"] == "PASS"


@pytest.mark.parametrize("tier,expected", [("hotfix", "SKIP"), ("epic", "SKIP"), ("standard", "FAIL")])
def test_a_missing_artifacts_folder_fails_only_where_artifacts_are_required(tmp_path: Path, tier: str,
                                                                              expected: str) -> None:
    assert _front(_tree(tmp_path, tier=tier))["frontmatter artifacts"] == expected


@pytest.mark.parametrize("disposition,expected", [
    ("WONT-DO\n\n## Disposition Rationale\nDropped, see commit c43df02e0.\n", "SKIP"),
    ("WONT-DO\n\n## Disposition Rationale\nNobody wants it.\n", "FAIL"),
    ("DROPPED\n\n## Disposition Rationale\nDropped, see commit c43df02e0.\n", "FAIL"),
])
def test_a_ticket_closed_without_a_build_needs_no_artifacts_folder(tmp_path: Path, disposition: str,
                                                                    expected: str) -> None:
    root = _tree(tmp_path, tier="standard")
    ticket = root / TICKETS / "done" / f"{TICKET}.md"
    ticket.write_text(ticket.read_text(encoding="utf-8") + f"\n## Disposition\n{disposition}", encoding="utf-8")
    assert _front(root)["frontmatter artifacts"] == expected


def test_a_ticket_with_no_file_fails(tmp_path: Path) -> None:
    assert _front(tmp_path / "empty")["frontmatter ticket"] == "FAIL"


INPROGRESS_FRONT = FRONT.replace("status: historical", "status: active").replace("phase: done", "phase: open")


def _inprogress_tree(root: Path, ticket_front: str) -> Path:
    _tree(root, ticket_front=ticket_front)
    done = root / TICKETS / "done" / f"{TICKET}.md"
    (root / TICKETS / "inprogress").mkdir(parents=True, exist_ok=True)
    done.rename(root / TICKETS / "inprogress" / done.name)
    return root


@pytest.mark.parametrize("folder,front,named", [
    ("done", FRONT, None),
    ("done", FRONT.replace("status: historical", "status: active"), "status: location requires status: 'historical', got 'active'"),
    ("done", FRONT.replace("phase: done", "phase: open"), "phase: location requires phase: 'done', got 'open'"),
    ("inprogress", INPROGRESS_FRONT, None),
    ("inprogress", INPROGRESS_FRONT.replace("phase: open", "phase: done"), "phase: location forbids phase: 'done'"),
])
def test_status_and_phase_must_agree_with_the_ticket_folder(tmp_path: Path, folder: str, front: str,
                                                            named: str | None) -> None:
    make = _tree if folder == "done" else _inprogress_tree
    root = make(tmp_path, ticket_front=front)
    steps = ct.close_ticket(TICKET, [], None, "abc123", runner=RealFrontmatter(), recorded=lambda _: True, root=root)
    step = next(s for s in steps if s.name == "frontmatter ticket")
    assert step.status == ("FAIL" if named else "PASS")
    if named:
        assert named in step.note
