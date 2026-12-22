#!/usr/bin/env python3
"""Run a hand close's five steps with one command and print one verdict (TCK-20261220-CLOSE-TICKET-ONE-COMMAND).

    python3 tools/gate_checks/close_ticket.py --ticket-id <TCK-ID> [--review-ref <PR#>#<comment id>] [--start-sha <sha>]
        [any record_hand_orchestrated_closure.py arguments: --tier --title --log-summary --events --path-reason ...]

Move the ticket to agent-working/tickets/done/ first, as before. The steps are the existing tools, each run unchanged as
a subprocess with its own output printed: record the closure (skipped when the ticket already has a hand-close run),
record the review (only with --review-ref), done_checker_static, the mechanism-registry changed-code check and the docs
search. Exit 1 when the closure record, the review record or done-checker fails, or when any tool crashes; what the two
report-only checks and done-checker's advisories find is WARN and exits 0.

Limit: "already recorded" means any hand-close run for the ticket id, so the second closure of a reopened ticket is not
recorded by this command; record it with record_hand_orchestrated_closure.py.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
# first on the path: a system package is also called `validate`
sys.path.insert(0, str(_REPO_ROOT / "tools" / "agent-monitoring"))
if str(_REPO_ROOT) not in sys.path:
    sys.path.append(str(_REPO_ROOT))
from validate import load_data_glob  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING  # noqa: E402

RECORD = "tools/agent-monitoring/record_hand_orchestrated_closure.py"
REVIEW = "tools/agent-monitoring/record_review.py"
DONE_CHECK = "tools/gate_checks/done_checker_static.py"
MECHANISM = "tools/mechanism_registry/mechanism_registry_changed_code_check.py"
DOCS = "tools/gate_checks/docs_search.py"
TIMEOUT_S = 600

Runner = Callable[[list[str]], "subprocess.CompletedProcess[str]"]


@dataclass(frozen=True)
class Step:
    """One line of the verdict, with the tool output it came from."""

    name: str
    status: str  # PASS | WARN | FAIL | SKIP
    note: str
    output: str = ""


def run_tool(args: list[str]) -> subprocess.CompletedProcess[str]:
    """Run one of the five scripts from the repo root and capture what it prints."""
    return subprocess.run([sys.executable, *args], cwd=_REPO_ROOT, capture_output=True, text=True, timeout=TIMEOUT_S)


def has_hand_run(ticket_id: str, data_root: Path | None = None) -> bool:
    """Say whether a hand-close run is already recorded for the ticket."""
    runs = load_data_glob(data_root or AGENT_MONITORING / "data", "runs")
    return any(r.get("ticket_id") == ticket_id and r.get("execution_mode") == "hand" for r in runs)


def _step(name: str, args: list[str], runner: Runner, judge: Callable[[int, str], tuple[str, str]]) -> Step:
    """Run one tool. A tool that cannot be run, or that `judge` cannot read, is a FAIL, never silence."""
    try:
        done = runner(args)
    except (OSError, subprocess.SubprocessError) as e:
        return Step(name, "FAIL", f"could not run: {type(e).__name__}: {e}")
    output = (done.stdout or "") + (done.stderr or "")
    status, note = judge(done.returncode, output)
    return Step(name, status, note, output)


def _judge_record(code: int, output: str) -> tuple[str, str]:
    return ("PASS", "recorded") if code == 0 else ("FAIL", f"rc={code}")


def _judge_review(code: int, output: str) -> tuple[str, str]:
    if code == 0:
        return "PASS", "recorded"
    if "already has a Review recorded as ok" in output:
        return "PASS", "already recorded"
    return "FAIL", f"rc={code}"


def _judge_done_check(code: int, output: str) -> tuple[str, str]:
    if code != 0 or "RESULT: PASS" not in output:
        return "FAIL", f"rc={code}"
    warns = [line for line in output.splitlines() if ": WARN" in line]
    return ("WARN", f"{len(warns)} advisory WARN") if warns else ("PASS", "all conditions")


def _judge_mechanism(code: int, output: str) -> tuple[str, str]:
    found = re.search(r"(\d+) drift finding\(s\), (\d+) implemented_by replacement", output)
    if code == 0 and "SKIPPED" in output:
        return "WARN", "the check skipped itself"
    if code != 0 or not found:
        return "FAIL", f"no result (rc={code})"
    drift, replaced = int(found[1]), int(found[2])
    return ("WARN" if drift or replaced else "PASS"), f"{drift} drift, {replaced} replaced"


def _docs_result(output: str) -> dict | None:
    for line in output.splitlines():
        if line.startswith("MARKER:"):
            try:
                return json.loads(line[len("MARKER:"):])
            except json.JSONDecodeError:
                return None
    return None


def _judge_docs(code: int, output: str) -> tuple[str, str]:
    result = _docs_result(output)
    if code != 0 or result is None:
        return "FAIL", f"no result (rc={code})"
    if result.get("error"):
        return "WARN", f"the search failed: {result['error']}"
    required = [d["path"] for d in result.get("required", [])]
    candidates = [d["path"] for d in result.get("candidate", [])]
    note = f"required: {', '.join(required) or 'none'}; {len(candidates)} candidate(s)"
    return ("WARN" if required else "PASS"), note


def merge_base(runner: Callable[..., "subprocess.CompletedProcess[str]"] = subprocess.run) -> str | None:
    """Return the merge base of HEAD and origin/main, the docs search's default start."""
    done = runner(["git", "merge-base", "HEAD", "origin/main"], cwd=_REPO_ROOT, capture_output=True, text=True, timeout=30)
    return done.stdout.strip() if done.returncode == 0 else None


def close_ticket(ticket_id: str, record_args: list[str], review_ref: str | None, start_sha: str | None,
                 runner: Runner = run_tool, recorded: Callable[[str], bool] = has_hand_run) -> list[Step]:
    """Run the five steps in order; a failing step never stops the ones after it."""
    steps = []
    if recorded(ticket_id):
        note = "a hand-close run is already recorded; nothing written"
        if record_args:
            note += f"; ignored arguments: {' '.join(record_args)}"
        steps.append(Step("record closure", "SKIP", note))
    elif record_args:
        steps.append(_step("record closure", [RECORD, "--ticket-id", ticket_id, *record_args], runner, _judge_record))
    else:
        steps.append(Step("record closure", "FAIL", "no hand-close run and no recorder arguments given"))
    if review_ref:
        steps.append(_step("record review", [REVIEW, "--ticket-id", ticket_id, "--review-ref", review_ref], runner,
                           _judge_review))
    else:
        steps.append(Step("record review", "SKIP", "no --review-ref"))
    steps.append(_step("done-checker", [DONE_CHECK, "--ticket-id", ticket_id], runner, _judge_done_check))
    steps.append(_step("mechanism registry", [MECHANISM, "--ticket-id", ticket_id], runner, _judge_mechanism))
    sha = start_sha or merge_base()
    if sha:
        steps.append(_step("docs search", [DOCS, "--start-sha", sha], runner, _judge_docs))
    else:
        steps.append(Step("docs search", "FAIL", "no --start-sha and no merge base with origin/main"))
    return steps


def render(ticket_id: str, steps: list[Step]) -> str:
    """Format each tool's output, one line per step and the overall verdict."""
    lines = []
    for step in steps:
        # the docs search prints one very long JSON line; its result is in the step's note
        body = "\n".join(line for line in step.output.splitlines() if not line.startswith("MARKER:"))
        if body.strip():
            lines += [f"--- {step.name} ---", body.rstrip()]
    lines.append("--- close_ticket ---")
    lines += [f"{step.status:4} {step.name}: {step.note}" for step in steps]
    verdict = "FAIL" if any(s.status == "FAIL" for s in steps) else "PASS"
    lines.append(f"VERDICT: {verdict} for {ticket_id}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, run the steps and exit 1 on any FAIL."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], allow_abbrev=False)
    parser.add_argument("--ticket-id", required=True)
    parser.add_argument("--review-ref", help="<PR number>#<comment id> of the planner's review comment")
    parser.add_argument("--start-sha", help="docs search base; default: merge base with origin/main")
    args, record_args = parser.parse_known_args(argv)
    steps = close_ticket(args.ticket_id, record_args, args.review_ref, args.start_sha)
    print(render(args.ticket_id, steps))
    return 1 if any(s.status == "FAIL" for s in steps) else 0


if __name__ == "__main__":
    sys.exit(main())
