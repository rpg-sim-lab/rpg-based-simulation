"""What tests left in a finished worker's worktree: which ignored files `headless_cli end` may remove with it.

Two kinds only. A path in `TEST_OUTPUT` is written again by the next test run, under the same name, so a text that cites
the name cites no copy of it. A folder of `data/runs/` is judged alone:
it may go when its name is one the engine makes up, every file in it is newer than the worker's first run, and its id is
cited nowhere. Everything else stays unknown, and unknown refuses.
"""
from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Fixed folders written by tests or `make code-health`; name each one, never `reports/` or `tmp/` as a whole.
TEST_OUTPUT = (
    "reports/arena_conquest/", "reports/arena_quests/", "reports/arena_regional/", "reports/arena_stress/",
    "reports/arena_tactics/", "reports/arena_test/", "reports/certification/", "reports/code_health/",
    "reports/test_timeout/", "reports/test_watchdog/", "reports/test_wipe/",
    "data/runs/broker-config-test/", "data/runs/disabled-broker/", "data/runs/disabled-inprocess/",
    "data/runs/kernel-shutdown-ordering-hazard-test/", "data/runs/run-observer-test/", "data/runs/simq-wire-test/",
    "data/runs/fieldparity_0/", "data/runs/fieldparity_150/", "data/runs/fieldparity_600/",
    "tmp/cert_test/", "tmp/reports/phase1/", "tmp/test_harness_contract/",
    "tmp/test_harness_resilience/", "tmp/test_recorder/", "tmp/test_run/",
    "tests/scratch/campaign_reports/", "tests/scratch/certification_report_test.json")
HOOK_LOG = "tmp/config_change.log"  # written here by `config_change_warning.py` until 2027-01; nothing reads it
SERVER_LOG = "uvicorn.log"  # the server of the websocket test writes it into the folder it runs in
LOCK_FILE = "visual_assets/catalog/.store.lock"  # names its last holder only; the next store command makes it again
RUNS = "data/runs/"
WORKER_STATUS = "workers"  # a folder of status files, one per anomaly worker, each judged alone
# The made-up names, and the part a text would cite: run ids of the engine and of a restored checkpoint, the runs of the
# hash-seed replay test (`_<pid>`), the runs of `calibrate_simq` and `entity_lifecycle_score`
# (`<world>_<seed>_<ticks>_<pid>_<hash>`, which many tests start), the status file of an anomaly worker nobody named.
_AUTOMATIC = tuple(re.compile(p) for p in (
    r"(run_\d{9,})_\d+_\d+_[0-9a-f]{8}", r"(restored_.+_\d+)_[0-9a-f]{8}", r"(replay_hashseed_(?:birth|plain)_\d+)",
    r"(.+_\d+_\d+_\d+)_[0-9a-f]{8}",
    WORKER_STATUS + r"/((?:live-)?worker-[0-9a-f]{8})\.json"))
CITING_PATHS = ("agent-working/tickets", "agent-working/stored_artifacts", "docs", "registries")
_GREP_TIMEOUT_S = 300


class CitationsUnreadableError(Exception):
    """A place that could cite a run could not be searched."""


@dataclass(frozen=True)
class Output:
    """The test output that goes with the worktree."""

    files: int = 0
    size: int = 0
    runs: tuple[str, ...] = ()


def files_under(wt: Path, entry: str) -> list[str]:
    """The files of one ignored entry of `git status`; a link is a file, and is not followed."""
    if not entry.endswith("/"):
        return [entry]
    found = []
    for folder, dirs, names in os.walk(wt / entry):
        linked = [d for d in dirs if (Path(folder) / d).is_symlink()]
        found += [(Path(folder) / name).relative_to(wt).as_posix() for name in names + linked]
    return found


def citation_key(run_id: str) -> str | None:
    """The part of an automatic run id that a text citing it holds, or None for a name someone chose."""
    return next((match[1] for pattern in _AUTOMATIC if (match := pattern.fullmatch(run_id))), None)


def _run_of(path: str) -> str:
    """The part of `data/runs/` a file is judged with: its run folder, or itself when it is a worker's status file."""
    rest = path.removeprefix(RUNS)
    folder = rest.split("/")[0]
    return rest if folder == WORKER_STATUS else folder


def _sort_entry(paths: list[str], entry: str) -> tuple[list[str], list[str], list[str]]:
    """The files of one entry as (listed test output, files inside a run, unknown)."""
    listed = [p for p in paths if p in (LOCK_FILE, HOOK_LOG, SERVER_LOG) or p.startswith(TEST_OUTPUT)]
    in_run = [p for p in paths if p not in listed and p.startswith(RUNS) and "/" in p.removeprefix(RUNS)]
    known = {*in_run, *listed}
    unknown = [p for p in paths if p not in known]
    return listed, in_run, [entry] if unknown and unknown == paths else unknown  # a wholly unknown folder: named once


def _why_not(wt: Path, run_id: str, inside: Iterable[str], since: datetime) -> str | None:
    if citation_key(run_id) is None:
        return "not an automatic run name"
    if any((wt / f).lstat().st_mtime < since.timestamp() for f in inside):
        return "older than the worker's first run"
    return None


def judge(wt: Path, entries: Iterable[str], since: datetime) -> tuple[Output, list[str]]:
    """What may go when no run in it is cited, and what may not."""
    files: list[str] = []
    unknown: list[str] = []
    runs: dict[str, list[str]] = {}
    for entry in entries:
        listed, in_run, strange = _sort_entry(files_under(wt, entry), entry)
        files += listed + in_run
        unknown += strange
        for path in in_run:
            runs.setdefault(_run_of(path), []).append(path)
    for run_id, inside in runs.items():
        if why := _why_not(wt, run_id, inside, since):
            unknown.append(f"{RUNS}{run_id} ({why})")
    return Output(len(files), sum((wt / f).lstat().st_size for f in files), tuple(sorted(runs))), unknown


def unsaved(wt: Path, entries: Iterable[str]) -> list[str]:
    """The ignored entries that are no test output. Every run counts, because no worker's start time says whose it is."""
    found: list[str] = []
    for entry in entries:
        _, in_run, strange = _sort_entry(files_under(wt, entry), entry)
        found += sorted({f"{RUNS}{_run_of(path)}" for path in in_run}) + strange
    return found


def _checked_out(repo: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                         timeout=60)
    if out.returncode != 0:
        raise CitationsUnreadableError("the worktrees could not be listed")
    return sorted({line.split()[1] for line in out.stdout.splitlines() if line.startswith("HEAD ")})


def _cited_in_git(repo: Path, keys: Iterable[str]) -> str:
    """Every key found in the text of origin/main and of each worktree's HEAD: open work is not on main yet."""
    patterns = [arg for key in keys for arg in ("-e", key)]
    out = subprocess.run(["git", "-C", str(repo), "grep", "-hoF", *patterns, "origin/main", *_checked_out(repo),
                          "--", *CITING_PATHS], capture_output=True, text=True, timeout=_GREP_TIMEOUT_S)
    if out.returncode not in (0, 1):  # 1 is no match
        raise CitationsUnreadableError(f"git grep failed: {out.stderr.strip()[:200]}")
    return out.stdout


def _pr_text(wt: Path, number: int) -> str:
    out = subprocess.run(["gh", "pr", "view", str(number), "--json", "body,comments,reviews"], cwd=wt,
                         capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    if out.returncode != 0:
        raise CitationsUnreadableError(f"PR #{number} could not be read")
    return out.stdout


def cited(repo: Path, wt: Path, number: int, run_ids: Iterable[str], folders: Iterable[Path]) -> list[str]:
    """The runs cited in git, in the PR, or in a text file of `folders` (run reports, handover notes)."""
    keys = {run_id: key for run_id in run_ids if (key := citation_key(run_id))}
    if not keys:
        return []
    try:
        texts = [_cited_in_git(repo, sorted(set(keys.values()))), _pr_text(wt, number)]
        texts += [f.read_text(encoding="utf-8", errors="replace") for folder in folders if folder.is_dir()
                  for f in sorted(folder.rglob("*")) if f.suffix in (".md", ".json", ".txt") and f.is_file()]
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CitationsUnreadableError(str(exc)) from exc
    return sorted(run_id for run_id, key in keys.items() if any(key in text for text in texts))
