"""What the CI run printed for the five guards: verdicts and values from the Slow regression job log (read-only).

The job runs each test in its own pytest process (``make simq-corpus-diversity-slow-isolated``); the log has an ``[isolated] <nodeid>`` line before each. This script splits the log on
those lines and, per test, takes the pytest summary line (``1 passed`` / ``1 failed``), the ``E`` assertion lines, and every number the guards print: a live pillar dict, the
``mean_score ... anchor_score ... per-trial values`` lines, the ``live='X'`` status message. A passing test prints nothing but its summary line.

Usage: ``python ci_extract.py --out ci_extract.json`` (fetches through ``gh``: a read-only ``gh run view --json`` and ``gh api .../jobs/<id>/logs``), or ``--log FILE`` for a saved log.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cells  # noqa: E402

STAMP = re.compile(r"^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ?")
ISOLATED = re.compile(r"^\[isolated\] (\S+)")
SUMMARY = re.compile(r"^(?:=+ )?(\d+ (?:failed|passed|error|errors|skipped)(?:, \d+ \w+)*)(?:,? \d+ warnings?)? in ([\d.]+)s")
MEAN = re.compile(r"(\w+): mean_score=(-?[\d.]+) across (\d+) trials outside tolerance of anchor_score=(-?[\d.]+) \(abs_floor=([\d.]+)\) -- per-trial values: (\[[^\]]*\])")
LIVE_STATUS = re.compile(r"(\S+ [A-Z]+): (pillar [^:]*?|[^:]*grade[^:]*?)(?:\(([^)]*)\))?: re-anchor")


def strip(line: str) -> str:
    """One log line without its timestamp prefix."""
    return STAMP.sub("", line.rstrip("\n"))


def split_blocks(text: str) -> Dict[str, List[str]]:
    """The log lines of each ``[isolated]`` test, each block ending at that test's own pytest summary line."""
    blocks: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for raw in text.splitlines():
        line = strip(raw)
        m = ISOLATED.match(line)
        if m:
            current = m.group(1)
            blocks[current] = []
        elif current is not None:
            blocks[current].append(line)
            if SUMMARY.match(line):   # the test's own pytest process ends here; what follows (the next process, the full-suite step) is not its output
                current = None
    return blocks


def dicts_in(line: str) -> List[Dict[str, Any]]:
    """Every ``{...}`` literal of the line that parses as a dict (the guards print the live pillar as ``-- {...}``)."""
    found = []
    for m in re.finditer(r"\{[^{}]*\}", line):
        try:
            value = ast.literal_eval(m.group(0))
        except (ValueError, SyntaxError):
            continue
        if isinstance(value, dict):
            found.append(value)
    return found


def parse_block(lines: List[str]) -> Dict[str, Any]:
    """Verdict, summary line, assertion lines and the numbers one test printed."""
    summary, elapsed = None, None
    for line in lines:
        m = SUMMARY.match(line)
        if m:
            summary, elapsed = m.group(1), float(m.group(2))
    e_lines = [ln[4:].rstrip() if ln.startswith("E   ") else ln for ln in lines if ln.startswith("E  ")]
    means = [{"pillar": m.group(1), "mean_score": float(m.group(2)), "trials": int(m.group(3)), "anchor_score": float(m.group(4)), "abs_floor": float(m.group(5)), "per_trial": ast.literal_eval(m.group(6))}
             for ln in e_lines for m in MEAN.finditer(ln)]
    means = [m for i, m in enumerate(means) if m not in means[:i]]   # the assertion message is echoed by the assert's own explanation line
    live = [d for ln in e_lines[:1] for d in dicts_in(ln)]
    verdict = "FAIL" if summary and "failed" in summary else "ERROR" if summary and "error" in summary else "PASS" if summary and "passed" in summary else "NO-SUMMARY"
    return {"verdict": verdict, "summary_line": summary, "elapsed_s": elapsed, "assertion": e_lines[:1], "message_lines": e_lines, "live_pillar_dicts": live, "mean_score_failures": means}


def extract(text: str) -> Dict[str, Any]:
    """The five guards' CI verdicts and values from the whole job log."""
    blocks = split_blocks(text)
    tests: Dict[str, Any] = {}
    for label, func, key, _pillars in cells.TESTS:
        node = cells.nodeid(func)
        tests[label] = {"test": func, "key": key, **(parse_block(blocks[node]) if node in blocks else {"verdict": "ABSENT"})}
    return {"run": cells.CI_RUN, "tests": tests, "isolated_blocks_in_log": len(blocks)}


def gh(*args: str) -> str:
    """A read-only ``gh`` call."""
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def fetch(run: str = cells.CI_RUN, repo: str = cells.CI_REPO) -> Dict[str, Any]:
    """The Slow regression job's log and the run's conclusion and head sha, through ``gh`` (read-only)."""
    meta = json.loads(gh("run", "view", run, "-R", repo, "--json", "jobs,conclusion,headSha"))
    jobs = [j for j in meta["jobs"] if j["name"] == cells.CI_JOB_NAME]
    if len(jobs) != 1:
        raise SystemExit(f"expected one job named {cells.CI_JOB_NAME!r} in run {run}, found {len(jobs)}")
    log = gh("api", f"repos/{repo}/actions/jobs/{jobs[0]['databaseId']}/logs")
    return {"head_sha": meta["headSha"], "run_conclusion": meta["conclusion"], "job_conclusion": jobs[0]["conclusion"], "job_id": jobs[0]["databaseId"],
            "log_sha256": hashlib.sha256(log.encode("utf-8")).hexdigest(), "log_lines": len(log.splitlines()), "log": log}


def main(argv: Optional[List[str]] = None) -> int:
    """Command line entry."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--log", type=Path, help="a saved job log (no gh call)")
    args = ap.parse_args(argv)
    meta: Dict[str, Any] = {}
    if args.log:
        text = args.log.read_text(encoding="utf-8", errors="replace")
        meta = {"log_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "log_file": str(args.log)}
    else:
        got = fetch()
        text = got.pop("log")
        meta = got
    doc = {**extract(text), **meta}
    args.out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"ci extract: {len(doc['tests'])} tests, {doc['isolated_blocks_in_log']} isolated blocks in the log; verdicts " + ", ".join(f"{k}={v['verdict']}" for k, v in doc["tests"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
