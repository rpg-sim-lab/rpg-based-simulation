"""Print the verified head, tree and script facts as a block to paste into an S9, S10 or S7 record.

TCK-20261209-A-SCRIPT-PRINTS-THE-RUN-AND-PUSH-RECORD-BLOCK. Every line of the block says what it found and ends with
`(executed: <the command>)`; a check that could not run says `NOT CHECKED` and why. A MISMATCH, a PRESENT path, a dirty tree
and a merge conflict are facts the block reports: they never change the exit code, so the block is for reading and never a
gate. Exit 0: every check ran. Exit 1: a check the caller asked for could not run. Exit 2: a usage error.

Read-only: no fetch, no checkout, no write. One exception, stated in `--help` and in the block header: `git merge-tree
--write-tree` adds tree objects to `.git/objects` (no file, ref or index entry changes).

Run it with -B so no `.pyc` is written:
    python3 -B -m tools.delivery.verify_record --head <40-character sha> [--worktree PATH] [--script PATH ...]
        [--absent PATH ...] [--branch NAME] [--base-ref origin/main]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.append(str(_REPO_ROOT))
# Reused as they are (ruling Q1): pr_status's runner types, its git wrapper and its gh JSON reader.
from tools.delivery.pr_status import CommandRunner, _gh_json, _git, default_run_command  # noqa: E402
from tools.gate_checks.changed_files import is_excluded  # noqa: E402

HEAD_RE = re.compile(r"^[0-9a-f]{40}$")
SHARD_PREFIX = "agent-working/agent-monitoring/data/"
# A plain text merge, which is what GitHub does with docs/REGISTRY.yaml. An empty driver cannot run, so git called the
# file conflicted even where the text merged cleanly.
MERGE_TREE_DRIVER_FLAG = "merge.registry-regen.driver=git merge-file %A %O %B"
HEADER = ("Record block, read-only: no fetch and no file written. `git merge-tree --write-tree` adds tree objects to "
          ".git/objects; nothing else changes.")


@dataclass(frozen=True)
class Line:
    """One line of the block; `ok` is False when the check could not run."""

    text: str
    ok: bool = True


@dataclass(frozen=True)
class Options:
    head: str
    worktree: str = "."
    scripts: tuple = ()
    absents: tuple = ()
    branch: Optional[str] = None
    base: str = "origin/main"
    has_gh: bool = True


def _executed(text: str, command: str, ok: bool = True) -> Line:
    return Line(f"{text} (executed: {command})", ok)


def _not_checked(reason: str, command: str) -> Line:
    return Line(f"NOT CHECKED: {reason} (executed: {command})", False)


def _git_out(run: CommandRunner, opts: Options, args: list) -> tuple:
    """(stdout, error, rendered command) of `git -C <worktree> <args>`; a non-zero exit is an error."""
    argv = ["-C", opts.worktree, *args]
    out, err = _git(run, argv)
    return out, err, "git " + " ".join(argv)


def head_line(run: CommandRunner, opts: Options) -> Line:
    out, err, command = _git_out(run, opts, ["rev-parse", "HEAD"])
    if err:
        return _not_checked(err, command)
    actual = out.strip()
    text = f"HEAD == {actual}" if actual == opts.head else f"MISMATCH: worktree HEAD is {actual}, expected {opts.head}"
    return _executed(text, command)


def parents_line(run: CommandRunner, opts: Options) -> Line:
    out, err, command = _git_out(run, opts, ["rev-list", "--parents", "-n", "1", opts.head])
    if err:
        return _not_checked(err, command)
    parents = out.split()[1:]
    return _executed(f"parents of {opts.head}: {' '.join(parents) or '(none, a root commit)'} ({len(parents)})", command)


def _porcelain_path(entry: str) -> str:
    path = entry[3:]
    return path.split(" -> ")[-1]


def porcelain_line(run: CommandRunner, opts: Options) -> Line:
    out, err, command = _git_out(run, opts, ["status", "--porcelain"])
    if err:
        return _not_checked(err, command)
    counts = {"tracked": 0, "untracked": 0, "shard_tracked": 0, "shard_untracked": 0}
    for entry in out.splitlines():
        if not entry.strip():
            continue
        shard = _porcelain_path(entry).startswith(SHARD_PREFIX)
        kind = "untracked" if entry.startswith("??") else "tracked"
        counts[("shard_" if shard else "") + kind] += 1
    state = "clean" if not (counts["tracked"] or counts["untracked"]) else "not clean"  # shards are dirty by design
    text = (f"porcelain {state}: {counts['tracked']} tracked-modified, {counts['untracked']} untracked; monitoring "
            f"shards counted apart: {counts['shard_tracked']} tracked-modified, {counts['shard_untracked']} untracked")
    return _executed(text, command)


def base_lines(run: CommandRunner, opts: Options) -> list:
    lines = []
    out, err, command = _git_out(run, opts, ["rev-parse", opts.base])
    lines.append(_not_checked(err, command) if err else _executed(f"base {opts.base} is {out.strip()} (local ref, not fetched)", command))
    out, err, command = _git_out(run, opts, ["rev-list", "--left-right", "--count", f"{opts.base}...{opts.head}"])
    if err:
        lines.append(_not_checked(err, command))
    else:
        behind, _, ahead = out.strip().partition("\t")
        lines.append(_executed(f"{behind} behind and {ahead} ahead of {opts.base}", command))
    return lines


def ancestry_line(run: CommandRunner, opts: Options) -> Line:
    argv = ["git", "-C", opts.worktree, "merge-base", "--is-ancestor", opts.base, opts.head]
    command = " ".join(argv)
    result = run(argv)
    if result.returncode == 0:
        return _executed(f"{opts.base} is an ancestor of the head", command)
    if result.returncode == 1:
        return _executed(f"{opts.base} is NOT an ancestor of the head", command)
    return _not_checked(f"exit {result.returncode}: {result.stderr.strip()[:200]}", command)


def merge_tree_line(run: CommandRunner, opts: Options) -> Line:
    argv = ["git", "-C", opts.worktree, "-c", MERGE_TREE_DRIVER_FLAG, "merge-tree", "--write-tree", opts.base, opts.head]
    command = " ".join(argv)
    result = run(argv)
    stderr = next((s.strip() for s in result.stderr.splitlines() if s.strip()), "")
    note = f" | stderr: {stderr}" if stderr else ""
    lines = result.stdout.splitlines()
    if result.returncode == 0 and lines:
        out, err, _ = _git_out(run, opts, ["rev-parse", f"{opts.head}^{{tree}}"])
        head_tree = out.strip() if not err else None
        tree = lines[0].strip()
        verdict = ("equals the head tree: nothing new to merge" if tree == head_tree
                   else f"differs from the head tree {head_tree or '(unreadable)'}")
        return _executed(f"merge-tree clean, result tree {tree} {verdict}{note}", command)
    if result.returncode == 1:
        paths = []
        for row in lines[1:]:
            if not row.strip():
                break
            path = row.partition("\t")[2]
            if path and path not in paths:
                paths.append(path)
        return _executed(f"merge-tree CONFLICTS in {len(paths)} path(s): {', '.join(paths) or '(none listed)'}{note}", command)
    return _not_checked(f"exit {result.returncode}: {result.stderr.strip()[:200]}", command)


def diff_lines(run: CommandRunner, opts: Options) -> list:
    out, err, command = _git_out(run, opts, ["diff", "--numstat", f"{opts.base}...{opts.head}"])
    if err:
        return [_not_checked(err, command)]
    src_files = added = deleted = 0
    groups: dict = {}
    for row in out.splitlines():
        parts = row.split("\t")
        if len(parts) != 3:
            continue
        plus, minus, path = parts
        top = "(excluded)" if is_excluded(path) else (path.split("/")[0] + "/" if "/" in path else "(root)")
        groups[top] = groups.get(top, 0) + 1
        if path.startswith("src/"):
            src_files += 1
            added += int(plus) if plus.isdigit() else 0
            deleted += int(minus) if minus.isdigit() else 0
    listing = ", ".join(f"{name} {count}" for name, count in sorted(groups.items())) or "none"
    return [_executed(f"src/ diff vs {opts.base}: {src_files} file(s), +{added}/-{deleted}", command),
            _executed(f"changed files by top-level directory ({sum(groups.values())} in all): {listing}", command)]


def kept_versions(script: Path) -> list:
    """Sibling files that keep an earlier version: `name.vN.ext` and `name.ext.vN`, sorted by N."""
    stem_form = re.compile(rf"^{re.escape(script.stem)}\.v(\d+){re.escape(script.suffix)}$")
    tail_form = re.compile(rf"^{re.escape(script.name)}\.v(\d+)$")
    found = []
    for sibling in script.parent.iterdir() if script.parent.is_dir() else []:
        match = stem_form.match(sibling.name) or tail_form.match(sibling.name)
        if match and sibling.is_file():
            found.append((int(match.group(1)), sibling))
    return [path for _, path in sorted(found)]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def script_lines(opts: Options) -> list:
    lines = []
    for name in opts.scripts:
        path = Path(name)
        command = f"sha256 of {name}, read in-process"
        try:
            lines.append(_executed(f"script {name} sha256 {_sha256(path)}", command))
            kept = kept_versions(path)
        except OSError as exc:
            lines.append(_not_checked(f"cannot read {name}: {exc}", command))
            continue
        listing = ", ".join(f"{sibling.name} {_sha256(sibling)}" for sibling in kept) or "none kept"
        lines.append(_executed(f"kept versions of {name}: {listing}", f"list of {path.parent}/ for {path.name}.vN and {path.stem}.vN{path.suffix}"))
    return lines


def absent_lines(opts: Options) -> list:
    lines = []
    for name in opts.absents:
        target = Path(opts.worktree) / name
        state = "PRESENT" if os.path.lexists(target) else "ABSENT"
        lines.append(_executed(f"{state}: {name}", f"lexists of {target}"))
    return lines


def _pr_text(prs: list, keys: tuple) -> str:
    if not prs:
        return "no PRs"
    return "; ".join("#{number} {state} ".format(**pr) + " ".join(f"{k}={pr.get(k)}" for k in keys) for pr in prs)


def remote_lines(run: CommandRunner, opts: Options) -> list:
    if not opts.branch:
        return []
    out, err, command = _git_out(run, opts, ["ls-remote", "origin", f"refs/heads/{opts.branch}"])
    if err:
        lines = [_not_checked(err, command)]
    elif not out.strip():
        lines = [_executed(f"no remote branch origin/{opts.branch}", command)]
    else:
        sha = out.split()[0]
        relation = "equals the head" if sha == opts.head else "differs from the head"
        lines = [_executed(f"origin/{opts.branch} is {sha}, which {relation}", command)]
    if not opts.has_gh:
        return lines + [Line("NOT CHECKED: gh not found (executed: shutil.which gh)")]
    for flag, keys, fields in (("--head", ("headRefOid", "baseRefName"), "number,state,headRefOid,baseRefName"),
                               ("--base", ("headRefName", "headRefOid"), "number,state,headRefName,headRefOid")):
        args = ["pr", "list", flag, opts.branch, "--state", "all", "--json", fields]
        command = "gh " + " ".join(args)
        data, error = _gh_json(run, args)
        lines.append(_not_checked(error, command) if error else _executed(f"gh pr list {flag} {opts.branch}: {_pr_text(data, keys)}", command))
    return lines


def build_block(opts: Options, run: CommandRunner = default_run_command) -> list:
    lines = [Line(HEADER), head_line(run, opts), parents_line(run, opts), porcelain_line(run, opts)]
    lines += base_lines(run, opts)
    lines += [ancestry_line(run, opts), merge_tree_line(run, opts)]
    lines += diff_lines(run, opts)
    return lines + script_lines(opts) + absent_lines(opts) + remote_lines(run, opts)


def render(lines: list) -> str:
    return "\n".join(f"- {line.text}" for line in lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -B -m tools.delivery.verify_record",
        description="Print the verified head, tree and script facts as a record block. Read-only; the one exception is that "
                    "`git merge-tree --write-tree` adds tree objects to .git/objects. Never a gate: exit 0 = every check ran, "
                    "1 = a check could not run, 2 = usage error.")
    parser.add_argument("--head", required=True, help="the full 40-character sha the record names")
    parser.add_argument("--worktree", default=".", help="the worktree to check (default: the current directory)")
    parser.add_argument("--script", action="append", default=[], help="a script to hash, with its kept .vN versions")
    parser.add_argument("--absent", action="append", default=[], help="a path that must be absent in the worktree")
    parser.add_argument("--branch", help="a branch to look up on origin (ls-remote) and in gh pr list")
    parser.add_argument("--base-ref", default="origin/main", help="the base the head is compared with (default: origin/main)")
    return parser


def main(argv: Optional[list] = None, run_command: CommandRunner = default_run_command,
         has_gh: Optional[bool] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if not HEAD_RE.match(args.head):
        parser.error("--head must be the full 40-character lowercase hex sha: a short ref is refused")
    opts = Options(head=args.head, worktree=args.worktree, scripts=tuple(args.script), absents=tuple(args.absent),
                   branch=args.branch, base=args.base_ref,
                   has_gh=shutil.which("gh") is not None if has_gh is None else has_gh)
    lines = build_block(opts, run_command)
    print(render(lines))
    return 0 if all(line.ok for line in lines) else 1


if __name__ == "__main__":
    sys.exit(main())
