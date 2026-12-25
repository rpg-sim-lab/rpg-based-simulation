#!/usr/bin/env python3
"""Advisory report of live worktree branches that change the same files (TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT).

Read-only: it compares committed paths, takes no lock and blocks nothing. A branch's set is what it changed since
its merge base with `--base`, minus what is already identical on the base, plus the backticked paths in the
"Files" section of the plan.md files it changed. Exit 0 also when overlaps are found; 2 when git cannot answer.
No fetch is done: the header names the base commit used, so a stale base is visible.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from tools.agent_working_paths import AGENT_MONITORING, STAGING_ARTIFACTS, STORED_ARTIFACTS, TICKETS
from tools.sessions.launch import _worktree_entries as worktree_entries
from tools.sessions.prune_branches import PROTECTED, PrData, _git, fetch_prs
from tools.sessions.roster import REPO_ROOT

IGNORE = (
    f"{AGENT_MONITORING.as_posix()}/*",  # per-batch shards and hook rows: every branch writes them
    (TICKETS / "working_log.csv").as_posix(),  # generated from those shards at week close
    "docs/REGISTRY.yaml",  # generated local copy
)
PLAN_ROOTS = (f"{STORED_ARTIFACTS.as_posix()}/", f"{STAGING_ARTIFACTS.as_posix()}/")
TEXT_PATHS = 10
_TOKEN = re.compile(r"`([A-Za-z0-9_./-]+)`")


class GitFailed(RuntimeError):
    """git could not answer, so no report can be trusted."""


@dataclass(frozen=True)
class BranchSet:
    name: str
    changed: frozenset[str]
    planned: frozenset[str]


@dataclass(frozen=True)
class SharedPath:
    path: str
    planned: bool  # at least one of the two branches only plans it


@dataclass(frozen=True)
class Overlap:
    first: str
    second: str
    paths: tuple[SharedPath, ...]


@dataclass(frozen=True)
class Stacked:
    first: str
    second: str
    how: str


@dataclass(frozen=True)
class Report:
    base: str
    base_sha: str
    base_date: str
    merged_filtered: bool
    compared: tuple[str, ...]
    finished: int
    detached: int
    plans_read: int
    plans_without_paths: int
    pairs: tuple[Overlap, ...]
    stacked: tuple[Stacked, ...]


def _covers(a: str, b: str) -> str | None:
    """The more specific of two entries when they overlap (an entry ending in `/` is a folder), else None."""
    if a == b or (a.endswith("/") and b.startswith(a)):
        return b
    return a if b.endswith("/") and a.startswith(b) else None


def find_overlaps(sets: Iterable[BranchSet], stacked: frozenset[frozenset[str]] = frozenset()) -> list[Overlap]:
    """Every pair with a common path, most common paths first then by name; stacked pairs are left out."""
    ordered = sorted(sets, key=lambda s: s.name)
    found = []
    for i, a in enumerate(ordered):
        for b in ordered[i + 1 :]:
            if frozenset((a.name, b.name)) in stacked:
                continue
            shared: dict[str, bool] = {}
            for x in a.changed | a.planned:
                for y in b.changed | b.planned:
                    if (path := _covers(x, y)) is None:
                        continue
                    planned = x not in a.changed or y not in b.changed
                    shared[path] = shared.get(path, True) and planned
            if shared:
                found.append(Overlap(a.name, b.name, tuple(SharedPath(p, shared[p]) for p in sorted(shared))))
    return sorted(found, key=lambda o: (-len(o.paths), o.first, o.second))


def planned_paths(text: str) -> frozenset[str]:
    """Backticked paths in the first `##` section whose title starts with "Files"."""
    found: set[str] = set()
    inside = False
    for line in text.splitlines():
        if line.startswith(("# ", "## ")):
            if inside:
                break
            inside = line.startswith("## ") and line[3:].strip().lower().startswith("files")
        elif inside:
            found.update(t for t in _TOKEN.findall(line) if "/" in t)
    return frozenset(found)


def _ignored(path: str) -> bool:
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in IGNORE)


def _ask(args: list[str], cwd: Path) -> str:
    result = _git(args, cwd)
    if result.returncode != 0:
        raise GitFailed(f"git {' '.join(args)}: {result.stderr.strip() or f'exit {result.returncode}'}")
    return result.stdout


def _diff(root: Path, old: str, new: str) -> dict[str, str]:
    """Path -> status letter between two commits."""
    fields = _ask(["diff", "--name-status", "--no-renames", "-z", old, new], root).split("\0")
    return dict(zip(fields[1::2], fields[0::2]))


def _branch_set(root: Path, base: str, name: str, tip: str) -> tuple[BranchSet, int, int]:
    """The branch's set, the number of plans read and how many of them gave no path."""
    own = _diff(root, _ask(["merge-base", base, tip], root).strip(), tip)
    differs = _diff(root, base, tip)
    changed = frozenset(p for p in own if p in differs and not _ignored(p))
    planned: set[str] = set()
    read = empty = 0
    for path in sorted(changed):
        if own[path] == "D" or not (path.startswith(PLAN_ROOTS) and path.endswith("/plan.md")):
            continue
        paths = planned_paths(_ask(["show", f"{tip}:{path}"], root))
        read += 1
        empty += not paths
        planned.update(p for p in paths if not _ignored(p))
    return BranchSet(name, changed, frozenset(planned)), read, empty


def _stacked(root: Path, tips: dict[str, str]) -> list[Stacked]:
    """Pairs among `tips` with the same tip, or where one branch contains the other."""
    found: dict[frozenset[str], Stacked] = {}
    for name in sorted(tips):
        refs = _ask(["for-each-ref", f"--contains={tips[name]}", "--format=%(refname)", "refs/heads"], root)
        for other in (r.removeprefix("refs/heads/") for r in refs.splitlines()):
            if other == name or other not in tips:
                continue
            how = "same tip" if tips[other] == tips[name] else f"{other} contains {name}"
            first, second = sorted((name, other))
            found[frozenset((name, other))] = Stacked(first, second, how)
    return sorted(found.values(), key=lambda s: (s.first, s.second))


def collect(root: Path, base: str, prs: PrData | None) -> Report:
    base_sha, base_date = _ask(["log", "-1", "--format=%h%x09%cs", f"{base}^{{commit}}", "--"], root).strip().split("\t")
    entries = worktree_entries(root)
    if not entries:
        raise GitFailed("git worktree list gave no worktree")
    sets: list[BranchSet] = []
    tips: dict[str, str] = {}
    finished = detached = read = empty = 0
    for entry in entries:
        if entry.get("bare"):
            continue
        name = str(entry.get("branch", "")).removeprefix("refs/heads/")
        tip = str(entry.get("HEAD", ""))
        if not name:
            detached += 1
        elif name in PROTECTED:
            continue
        elif prs is not None and tip in prs.merged.get(name, ()):
            finished += 1
        else:
            branch, plans, without = _branch_set(root, base, name, tip)
            read += plans
            empty += without
            sets.append(branch)
            if branch.changed:
                tips[name] = tip
    stacked = _stacked(root, tips)
    skip = frozenset(frozenset((s.first, s.second)) for s in stacked)
    return Report(base, base_sha, base_date, prs is not None, tuple(sorted(s.name for s in sets)), finished,
                  detached, read, empty, tuple(find_overlaps(sets, skip)), tuple(stacked))


def render(report: Report) -> str:
    merged = f"{report.finished} merged branch(es) skipped" if report.merged_filtered else "merged branches could not be filtered"
    lines = [
        f"base {report.base} {report.base_sha} ({report.base_date}); {len(report.compared)} branch(es) compared; {merged}",
        f"detached worktrees not compared: {report.detached}",
        f"plans read: {report.plans_read}; with no path: {report.plans_without_paths}",
        f"overlapping pairs: {len(report.pairs)}" if report.pairs else "no overlapping pair",
    ]
    for pair in report.pairs:
        lines.append(f"{pair.first} + {pair.second}: {len(pair.paths)}")
        lines += [f"  {p.path}{' (planned)' if p.planned else ''}" for p in pair.paths[:TEXT_PATHS]]
        if len(pair.paths) > TEXT_PATHS:
            lines.append(f"  ... and {len(pair.paths) - TEXT_PATHS} more")
    lines += [f"stacked: {s.first} + {s.second} ({s.how})" for s in report.stacked]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report live worktree branches that change the same files (advisory).")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--base", default="origin/main", help="ref to compare against (not fetched)")
    parser.add_argument("--branch", help="only the pairs that include this branch")
    parser.add_argument("--no-gh", action="store_true", help="do not ask gh which branches are already merged")
    parser.add_argument("--json", action="store_true", help="print every pair with every path as JSON")
    args = parser.parse_args(argv)
    try:
        report = collect(args.root, args.base, None if args.no_gh else fetch_prs(args.root))
    except (GitFailed, OSError) as exc:
        print(f"branch_overlap: {exc}", file=sys.stderr)
        return 2
    if args.branch:
        if args.branch not in report.compared:
            print(f"branch_overlap: {args.branch} is not among the compared branches", file=sys.stderr)
        report = replace(report,
                         pairs=tuple(p for p in report.pairs if args.branch in (p.first, p.second)),
                         stacked=tuple(s for s in report.stacked if args.branch in (s.first, s.second)))
    print(json.dumps(asdict(report), indent=2) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
