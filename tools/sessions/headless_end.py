"""`headless_cli end <ticket>`: remove a finished worker's worktree, or name the failed check and change nothing.

The worktree is the one the ticket's newest run record names. Never `--force`; the branch is kept. The one thing
carried out of it is the monitoring rows the worker's tree holds that its HEAD does not: they go to the caller's own
branch shard and are read back before the source is restored
(TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS).
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml

from tools.agent_working_paths import AGENT_MONITORING
from tools.sessions import headless_end_output as ho
from tools.sessions import headless_runs as hr
from tools.sessions import state as st
from tools.sessions.roster import AUTHORITY_REL_PATH, load_roster

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(_REPO_ROOT / "tools" / "agent-monitoring"))
from monitoring_batch_identifier import resolve_batch_identifier  # noqa: E402

END_ACTION = "end_headless_worktree"
START_ACTION = "start_headless_worker"
REMOVE_MERGED_ACTION = "remove_merged_worktree"
AUTHORITY_REF = "origin/main"
_OWNER_COMMENT = re.compile(r"#\d+ \d{6,}")
SHARDS = (AGENT_MONITORING / "data").as_posix() + "/"
# Ignored files that removing a worktree may take with it: caches, generated copies and session-hook state.
CACHE_DIRS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".complexipy_cache",
                        ".hypothesis", ".import_linter_cache"})
GENERATED = ("docs/REGISTRY.yaml", "agent-working/.index/", ".claude/tool_starts/", ".claude/current_batch",
             ".claude/current_run.*", ".claude/.current_session_id", ".claude/.disk_warn.*",
             ".claude/.epic_staleness_state.json", ".claude/.retro_nudge_state.json",
             # Godot's import cache, the pictures `get_art.py` exports again, what the engine writes beside the add-on
             "viewer/.godot/", "viewer/art/export/", "viewer/addons/gdUnit4/*.uid", "viewer/addons/gdUnit4/*.import")


@dataclass(frozen=True)
class Ended:
    """What was removed, and where the rows the worker had not committed went."""

    worktree: str
    branch: str
    pr: int
    saved_rows: int
    saved_to: tuple[str, ...]
    output: ho.Output  # test output that went with the worktree


def _refuse(check: str, why: str) -> hr.RunRefused:
    return hr.RunRefused(f"{check}: {why}; nothing was changed")


def _git(tree: Path, *args: str) -> str:
    out = subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise _refuse("git", f"git {' '.join(args)} failed in {tree}: {out.stderr.strip()}")
    return out.stdout


# ---- the checks ----------------------------------------------------------------------------------

def check_authority(repo: Path, action: str, environ: Mapping[str, str]) -> str:
    """The caller's seat, when origin/main grants it `action`: a grant on the caller's own branch does not count."""
    if environ.get(hr.MARKER):
        raise _refuse("authority", "a headless worker may not start or end runs")
    caller = environ.get("SESSION_ROLE", "")
    _git(repo, "fetch", "-q", "origin", "main")
    raw = yaml.safe_load(_git(repo, "show", f"{AUTHORITY_REF}:{AUTHORITY_REL_PATH.as_posix()}")) or {}
    for grant in ((raw.get("authority") or {}).get(caller) or {}).get("grants") or []:
        actions = grant.get("action")
        actions = [actions] if isinstance(actions, str) else actions or []
        if action in actions and _OWNER_COMMENT.search(str(grant.get("source", ""))):
            return caller
    raise _refuse("authority", f"{AUTHORITY_REF}:{AUTHORITY_REL_PATH.as_posix()} grants no {action} "
                  f"with an owner comment id to {caller or 'a session with no SESSION_ROLE'}")


def _ticket_run(state_root: Path, ticket_id: str, caller: str) -> hr.RunRecord:
    """The newest run of the ticket, after every run of the ticket or of its worktree is seen closed and the caller's own."""
    every = hr.all_runs(state_root)
    mine = [r for r in every if r.ticket_id == ticket_id]
    if not mine:
        raise _refuse("run-record", f"no run of {ticket_id}")
    trees = {r.worktree for r in mine}
    for run in every:
        if run.planner != caller and (run.ticket_id == ticket_id or run.worktree in trees):
            raise _refuse("planner", f"run {run.run_id} is a worker of {run.planner}, not of {caller}")
        if run.ended_at is None and (run.ticket_id == ticket_id or run.worktree in trees):
            raise _refuse("run-closed", f"run {run.run_id} is open (`headless_cli runs`)")
        if run.worktree in trees and hr.marked_processes(run.run_id):
            raise _refuse("run-closed", f"processes of run {run.run_id} are still alive")
    return mine[-1]


def _shared_worktrees(repo: Path, main: Path) -> set[Path]:
    roster = load_roster(repo)
    names = {w.name for w in roster.worktrees} | {r.worktree for r in roster.roles if r.worktree}
    return {(main / ".claude" / "worktrees" / name).resolve() for name in names}


def _main_checkout(repo: Path) -> Path:
    return Path(_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent.resolve()


def _check_worktree(repo: Path, caller_tree: Path, wt: Path, branch: str) -> None:
    main = _main_checkout(repo)
    listed = {Path(line[len("worktree "):]).resolve()
              for line in _git(repo, "worktree", "list", "--porcelain").splitlines() if line.startswith("worktree ")}
    if wt == main:
        raise _refuse("worktree", f"{wt} is the main checkout")
    if wt in _shared_worktrees(repo, main):
        raise _refuse("worktree", f"{wt} is a shared worktree of the roster")
    if wt == caller_tree:
        raise _refuse("worktree", f"{wt} is the worktree you are in")
    if wt not in listed or not wt.is_dir():
        raise _refuse("worktree", f"{wt} is not a worktree of this repository")
    current = _git(wt, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if current != branch:
        raise _refuse("worktree", f"{wt} is on {current}, the run was on {branch}")


def _check_lease(state_root: Path, wt: Path) -> None:
    lease = st.read_lease(state_root, wt)
    if lease is not None and (lease.process is None or st.is_live(lease.process)):
        raise _refuse("lease", f"{lease.role} holds a live writer lease on {wt}")


def _merged_pr(wt: Path, branch: str) -> int:
    """The number of the merged PR whose head is the worktree's HEAD; an unreadable `gh` refuses."""
    try:
        out = subprocess.run(["gh", "pr", "list", "--head", branch, "--state", "all", "--json",
                              "number,state,headRefOid"], cwd=wt, capture_output=True, text=True, timeout=60,
                             stdin=subprocess.DEVNULL)
        rows = json.loads(out.stdout) if out.returncode == 0 else None
        found = [(str(r["state"]), str(r["headRefOid"]), int(r["number"])) for r in rows]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        raise _refuse("pr-merged", f"gh could not be read for {branch}") from exc
    if any(state == "OPEN" for state, _, _ in found):
        raise _refuse("pr-merged", f"{branch} has an open PR")
    merged = [(head, number) for state, head, number in found if state == "MERGED"]
    if not merged:
        raise _refuse("pr-merged", f"no merged PR of {branch}")
    head = _git(wt, "rev-parse", "HEAD").strip()
    for pr_head, number in merged:
        if pr_head == head:
            return number
    raise _refuse("pr-head", f"the branch head {head[:9]} is not the merged PR's head {merged[0][0][:9]}")


def _dirty_shards(wt: Path) -> list[tuple[str, bool]]:
    """(path, tracked) of every entry of `git status`; only modified or new monitoring shards are tolerated."""
    found = []
    for entry in filter(None, _git(wt, "status", "--porcelain", "-z", "--untracked-files=all").split("\0")):
        code, path = entry[:2], entry[3:]
        if code not in (" M", "??") or not path.startswith(SHARDS) or not path.endswith(".jsonl"):
            raise _refuse("status", f"`git status` shows {entry.strip()}")
        found.append((path, code == " M"))
    return found


def _removable_ignored(wt: Path, path: str) -> bool:
    if CACHE_DIRS & set(Path(path).parts):
        return True
    if path == "graphify-out":
        return (wt / path).is_symlink()
    return any(path == g or (g.endswith("/") and path.startswith(g)) or fnmatch.fnmatchcase(path, g)
               for g in GENERATED)


def _ignored_entries(wt: Path) -> list[str]:
    """What git ignores in the worktree, without the caches and generated copies."""
    listed = _git(wt, "status", "--porcelain", "-z", "--ignored=matching", "--untracked-files=all").split("\0")
    return [e[3:] for e in listed if e.startswith("!! ") and not _removable_ignored(wt, e[3:])]


def unsaved_ignored(wt: Path) -> list[str]:
    """Ignored files that `git worktree remove` would delete without a word and that no test writes again."""
    return ho.unsaved(wt, _ignored_entries(wt))


def _check_ignored(repo: Path, state_root: Path, run: hr.RunRecord, wt: Path, number: int) -> ho.Output:
    """The test output that may go with the worktree; anything else that is ignored and no known cache refuses."""
    entries = _ignored_entries(wt)
    runs = [r for r in hr.all_runs(state_root) if r.ticket_id == run.ticket_id or r.worktree == run.worktree]
    output, unknown = ho.judge(wt, entries, min(datetime.fromisoformat(r.started_at) for r in runs))
    if unknown:
        raise _refuse("ignored", f"ignored files that are no known cache or test output: {', '.join(unknown[:10])}")
    folders = [hr.run_dir(state_root, r.ticket_id, r.run_id) for r in runs]
    try:
        found = ho.cited(repo, wt, number, output.runs, [*folders, _main_checkout(repo) / ".claude" / "handover"])
    except ho.CitationsUnreadableError as exc:
        raise _refuse("ignored", f"cannot tell whether a run in {ho.RUNS} is cited: {exc}") from exc
    if found:
        raise _refuse("ignored", f"runs in {ho.RUNS} that a ticket, a doc, the PR, a note or a report cites: "
                      f"{', '.join(found[:10])}")
    return output


# ---- carrying the rows out -----------------------------------------------------------------------

@dataclass(frozen=True)
class _Shard:
    source: str  # repo-relative path in the worker's tree
    tracked: bool
    seen: bytes  # the source as read; it is restored only while unchanged
    target: Path  # the caller's own branch shard of the same week and table
    rows: tuple[bytes, ...]  # rows the worker's HEAD does not have


def _plan_shard(wt: Path, caller_tree: Path, identifier: str, path: str, tracked: bool) -> _Shard:
    seen = (wt / path).read_bytes()
    committed = Counter(_git(wt, "show", f"HEAD:{path}").encode().splitlines() if tracked else [])
    rows = []
    for row in seen.splitlines():
        if committed[row]:
            committed[row] -= 1
        elif row:
            rows.append(row)
    table = Path(path).name.split(".")[-2]
    return _Shard(path, tracked, seen, caller_tree / Path(path).parent / f"{identifier}.{table}.jsonl", tuple(rows))


def _plan_shards(wt: Path, caller_tree: Path, dirty: list[tuple[str, bool]]) -> list[_Shard]:
    if not dirty:
        return []
    branch = _git(caller_tree, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch in ("HEAD", "main"):
        raise _refuse("status", f"rows to save need a caller on its own branch, not {branch}")
    identifier = resolve_batch_identifier(caller_tree)
    return [_plan_shard(wt, caller_tree, identifier, path, tracked) for path, tracked in dirty]


def _save(shard: _Shard) -> None:
    """Append the rows to the caller's shard and read them back."""
    shard.target.parent.mkdir(parents=True, exist_ok=True)
    before = shard.target.read_bytes() if shard.target.is_file() else b""
    gap = b"\n" if before and not before.endswith(b"\n") else b""
    added = gap + b"".join(row + b"\n" for row in shard.rows)
    with shard.target.open("ab") as out:
        out.write(added)
    if not shard.target.read_bytes().endswith(added):
        raise hr.RunRefused(f"save: {shard.target} did not read back; {shard.source} is left as it was")


def _restore(wt: Path, shard: _Shard) -> None:
    source = wt / shard.source
    if source.read_bytes() != shard.seen:
        raise hr.RunRefused(f"save: {source} changed while its rows were saved; the worktree is kept")
    if shard.tracked:
        out = subprocess.run(["git", "-C", str(wt), "show", f"HEAD:{shard.source}"], capture_output=True, timeout=60)
        if out.returncode != 0:
            raise hr.RunRefused(f"save: HEAD:{shard.source} is unreadable; the worktree is kept")
        source.write_bytes(out.stdout)
    else:
        source.unlink()  # every row of it is in the caller's shard


# ---- end -----------------------------------------------------------------------------------------

def end(repo: Path, state_root: Path, ticket_id: str, cwd: Path,
        environ: Mapping[str, str] = os.environ) -> Ended:
    """Run every check, save the unsaved rows, then `git worktree remove` without force."""
    caller = check_authority(repo, END_ACTION, environ)
    run = _ticket_run(state_root, ticket_id, caller)
    wt = Path(run.worktree).resolve()
    caller_tree = Path(_git(cwd, "rev-parse", "--show-toplevel").strip()).resolve()
    _check_worktree(repo, caller_tree, wt, run.branch)
    _check_lease(state_root, wt)
    number = _merged_pr(wt, run.branch)
    dirty = _dirty_shards(wt)
    output = _check_ignored(repo, state_root, run, wt, number)
    shards = _plan_shards(wt, caller_tree, dirty)
    for shard in shards:
        _save(shard)
    for shard in shards:
        _restore(wt, shard)
    left = _git(wt, "status", "--porcelain", "--untracked-files=all").strip()
    if left:
        raise hr.RunRefused(f"status: still not empty after saving the rows, the worktree is kept: {left[:300]}")
    _git(repo, "worktree", "remove", str(wt))
    saved = tuple(sorted({s.target.relative_to(caller_tree).as_posix() for s in shards if s.rows}))
    return Ended(str(wt), run.branch, number, sum(len(s.rows) for s in shards), saved, output)
