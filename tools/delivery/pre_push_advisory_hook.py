#!/usr/bin/env python3
"""Advisory-only `PreToolUse` hook for `Bash`, firing on `git push` (TCK-20260924-DELIVERY-
PRE-PUSH-ADVISORY): says what it checked, never blocks.

Mirrors `tools/agent-monitoring/cd_prefix_advisory_hook.py`'s exact shape (pure detection
functions + a thin stdin-JSON `main()`, wrapped in `try/except: pass`, printing
`hookSpecificOutput.additionalContext` only when there is something to report, always exiting 0).
Lives under `tools/delivery/`, not `tools/agent-monitoring/`, despite following that module's
shape — the epic's own ordering constraint forbids touching `tools/agent-monitoring/` ahead of
`TCK-20260924-DELIVERY-COST-MEASUREMENT`.

**Matcher and target** (TCK-20261116-PRE-PUSH-ADVISORY-CHECKS-THE-PUSH-TARGET): `tools/delivery/push_target.py` reads the
command. It fires only on `git push` at a real command position (never in a heredoc body, a quoted string or a comment), and
says which directory and which ref are pushed. Every check runs its git commands in that directory, and the branch checks (A,
C, D, E, G, H) look at the pushed ref, not at the session's own directory. When the directory or ref cannot be told, one line
says so and no check of the pushed branch or directory runs. When the pushed ref is not what the directory has checked out,
the checks that can only read files on disk (D, H) are left out. A push that only deletes a remote branch runs no check.

Checks A-G, each read-only against local refs (no network call — an offline-first design so this
hook cannot itself become a source of the Fortiguard TLS-block failure mode this epic elsewhere
defends against):

- **A — commit subjects name a real ticket.** Every commit on the branch ahead of `origin/main`
  should reference a `TCK-` ID that resolves to a real file somewhere under `agent-working/tickets/` (a ticket
  legitimately moves `inprogress/` -> `done/` during its own branch's life, so the search is
  recursive, not directory-specific).
- **B — the current week's `agent-working/agent-monitoring/data/YYYY-Www/*.jsonl` shard is staged.** The
  monitoring hooks rewrite it on nearly every tool call, so an unstaged shard at push time is the
  default failure mode, not an unusual one.
- **C — the branch is not a finished, squash-merged one.** Detects the specific shape from
  `docs/guides/delivery_process.md`'s "PR Lifecycle" step 8 (renumbered from step 7 by
  TCK-20260928-PR-LIFECYCLE-OMITS-RENDER-AFTER-FOLD-IN's new step 4): commits exist ahead of `origin/main`
  (`git rev-list --count`), `HEAD` is genuinely not an ancestor of `origin/main`
  (`git merge-base --is-ancestor`), the two-ref content diff (`git diff origin/main HEAD`) is
  empty, yet the three-dot ancestor-based diff (`git diff origin/main...HEAD`) is not — the
  reliable discriminator this repo's own CLAUDE.md prose describes, operationalized as code. A
  branch merely behind `main` (no squash-merge involved) fails the ancestor/content conditions and
  is correctly never flagged.

- **D — CI lanes this push touches (advisory).** `tools/delivery/ci_lanes.py` reads `.github/workflows/test.yml`
  and, for `git diff --name-only <base>...HEAD`, names the path-filtered lanes that will run and the always-on lanes
  whose pytest paths hold a changed file, plus the one command that runs them. It never runs a test (hook
  timeouts) and says nothing when no lane is specifically touched.

- **G — a hand-edited parity ledger shard (advisory, TCK-20261113-PRE-PUSH-CHECKS-HAND-EDITED-PARITY-LEDGER-SHARDS).** Only when
  the branch diff touches `docs/parity_ledger/*.yaml`: each such shard as pushed must parse into a list of mappings with ids, and
  its new or changed entries must pass `parity_ledger_writer.validate_entry` (legacy entries are exempt). The line names the writer.

- **H — an uncited overlap with an open ticket (advisory, TCK-20261119-FILED-TICKETS-ARE-SCANNED-FOR-OVERLAP-WITH-OPEN-TODOS).** For each
  `todos/` or `inprogress/` ticket file the branch diff adds or changes, `tools/gate_checks/ticket_overlap_check.py` prints at most one line naming the
  top two open tickets the draft overlaps and does not cite (a locator, not a verdict; about half its hits are cited-and-fine). A push that adds no such
  file pays nothing. Unlike the others, a scanner that FAILS is a named warning here, not silence.

Every check degrades to "no finding" on any git-command failure (detached HEAD, no local
`origin/main` ref, non-tracking branch) rather than raising — this hook must never traceback, and
an uncertain check says nothing, not something wrong.

Out of scope, deliberately: fixing anything found (no auto-staging, no rewriting commit messages,
no branch creation, no history rewrite — report only), any blocking behavior under any
circumstance, and any network call.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import List, NamedTuple, Optional
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
from tools.agent_working_paths import AGENT_MONITORING, STORED_ARTIFACTS, TICKETS, posix  # noqa: E402
from tools.delivery import push_target  # noqa: E402

_TICKET_ID_RE = re.compile(r"TCK-[0-9]{8}-[A-Z0-9-]+")
_DEFAULT_TICKETS_ROOT = TICKETS


class CommandResult(NamedTuple):
    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class PushTarget:
    """What the checks look at: the pushed ref, and the top of the working tree it is pushed from."""

    directory: Optional[Path] = None  # None: the process's own directory
    ref: str = "HEAD"
    checked_out: bool = True  # whether the directory's files are the pushed ref's

    def path(self, relative) -> Path:
        return Path(relative) if self.directory is None else self.directory / relative


HERE = PushTarget()


def default_run_command(cmd: list, timeout: int = 30, cwd: Optional[Path] = None) -> CommandResult:
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return CommandResult(completed.returncode, completed.stdout, completed.stderr)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return CommandResult(1, "", str(exc))


def is_git_push_command(command: str) -> bool:
    return push_target.read_push(command, os.sep).kind != push_target.NONE


def resolve_target(read: push_target.PushRead) -> Optional[PushTarget]:
    """The target of a push whose command was readable; None when git cannot confirm the directory or the ref."""
    top = default_run_command(["git", "rev-parse", "--show-toplevel"], cwd=Path(read.directory))
    if top.returncode != 0 or not top.stdout.strip():
        return None
    directory = Path(top.stdout.strip())
    if read.ref == "HEAD":
        return PushTarget(directory)
    commits = [default_run_command(["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd=directory)
               for ref in (read.ref, "HEAD")]
    if commits[0].returncode != 0:
        return None
    return PushTarget(directory, read.ref, commits[0].stdout == commits[1].stdout)


def _ticket_finder(run_command, tickets_root: Path, target: PushTarget):
    """`ticket_id -> bool`: on disk when the pushed ref is checked out, else in the pushed ref's tree."""
    if target.checked_out:
        root = target.path(tickets_root)
        return lambda ticket_id: next(root.rglob(f"{ticket_id}.md"), None) is not None
    listed = run_command(["git", "ls-tree", "-r", "--name-only", target.ref, "--", posix(tickets_root)])
    names = {line.rsplit("/", 1)[-1] for line in listed.stdout.splitlines()}
    return lambda ticket_id: f"{ticket_id}.md" in names


def check_commit_subjects(
    run_command=default_run_command,
    base_ref: str = "origin/main",
    tickets_root: Path = _DEFAULT_TICKETS_ROOT,
    target: PushTarget = HERE,
) -> List[str]:
    result = run_command(["git", "log", f"{base_ref}..{target.ref}", "--format=%h\t%s"])
    if result.returncode != 0:
        return []

    findings = []
    has_ticket = None
    for line in result.stdout.splitlines():
        if "\t" not in line:
            continue
        sha, subject = line.split("\t", 1)
        ids = _TICKET_ID_RE.findall(subject)
        if not ids:
            findings.append(f"pre-push: commit {sha} subject names no ticket ID: {subject!r}")
            continue
        for ticket_id in ids:
            has_ticket = has_ticket or _ticket_finder(run_command, tickets_root, target)
            if not has_ticket(ticket_id):
                findings.append(
                    f"pre-push: commit {sha} references {ticket_id}, but no ticket file exists "
                    f"anywhere under {tickets_root}/"
                )
    return findings


def _current_iso_week() -> str:
    iso = datetime.now(timezone.utc).isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def check_monitoring_shard_staged(run_command=default_run_command) -> List[str]:
    week = _current_iso_week()
    shard_dir = f"{posix(AGENT_MONITORING)}/data/{week}/"
    result = run_command(["git", "status", "--porcelain", "--", shard_dir])
    if result.returncode != 0:
        return []
    dirty = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not dirty:
        return []
    return [
        f"pre-push: {shard_dir} has dirty/untracked file(s) not staged for this push: "
        f"{'; '.join(dirty)}"
    ]


def check_squash_merged_finished(run_command=default_run_command, base_ref: str = "origin/main",
                                 target: PushTarget = HERE) -> List[str]:
    ref = target.ref
    ahead = run_command(["git", "rev-list", "--count", f"{base_ref}..{ref}"])
    if ahead.returncode != 0:
        return []
    try:
        ahead_count = int(ahead.stdout.strip())
    except ValueError:
        return []
    if ahead_count == 0:
        return []

    is_ancestor = run_command(["git", "merge-base", "--is-ancestor", ref, base_ref])
    if is_ancestor.returncode == 0:
        return []  # the ref is an ancestor of base_ref -- ordinary case, not the finished-branch shape

    two_dot = run_command(["git", "diff", "--shortstat", base_ref, ref])
    if two_dot.returncode != 0 or two_dot.stdout.strip():
        return []  # fetch failed, or there IS real new content -- not the finished-branch shape

    three_dot = run_command(["git", "diff", "--shortstat", f"{base_ref}...{ref}"])
    if three_dot.returncode != 0 or not three_dot.stdout.strip():
        return []

    return [
        "pre-push: this branch looks squash-merged and finished — its content already matches "
        f"{base_ref} (no real diff), yet its own commits are not ancestors of {base_ref}. "
        "Pushing further commits here has no path to main. Cut a fresh branch off "
        f"{base_ref} for new work; never push further to this one."
    ]


def check_ci_lanes(run_command=default_run_command, base_ref: str = "origin/main", target: PushTarget = HERE) -> List[str]:
    if not target.checked_out:
        return []  # test.yml is read from disk, which is not the pushed ref
    try:
        diff = run_command(["git", "diff", "--name-only", f"{base_ref}...{target.ref}"])
        if diff.returncode != 0:
            return []
        changed = [p for p in diff.stdout.splitlines() if p.strip()]
        if not changed:
            return []
        from tools.delivery import ci_lanes

        workflow = ci_lanes.load_workflow(*([] if target.directory is None else [target.path(".github/workflows/test.yml")]))
        names = [v.lane for v in ci_lanes.touched(workflow, ci_lanes.resolve(workflow, changed))]
    except Exception:
        return []  # an uncertain check says nothing
    if not names:
        return []
    return [
        f"pre-push: this push touches CI lane(s) {', '.join(names)} (CI also runs every unfiltered lane on a PR). "
        "Run the touched ones first: `python3 -m tools.delivery.ci_lanes --run` "
        "(`--list` shows the commands and hints)."
    ]


_LEDGER_SHARD = re.compile(r"^docs/parity_ledger/[^/]+\.yaml$")


def check_parity_ledger_shards(run_command=default_run_command, base_ref: str = "origin/main",
                               target: PushTarget = HERE) -> List[str]:
    """Check G (TCK-20261113-PRE-PUSH-CHECKS-HAND-EDITED-PARITY-LEDGER-SHARDS): a hand-edited docs/parity_ledger/*.yaml that
    does not parse, or whose new or changed entries break the ledger rules, warns before CI does. Structural check on each
    changed shard as pushed, plus validate_entry on entries new or changed against `base_ref`; legacy entries are exempt.
    Warn-only; no ledger change, or any error, says nothing."""
    try:
        diff = run_command(["git", "diff", "--name-only", f"{base_ref}...{target.ref}"])
        if diff.returncode != 0:
            return []
        shards = [p for p in diff.stdout.splitlines() if _LEDGER_SHARD.match(p)]
        if not shards:
            return []
        from tools import parity_ledger_writer

        problems: List[str] = []
        for path in shards:
            head = run_command(["git", "show", f"{target.ref}:{path}"])
            if head.returncode != 0:
                continue  # deleted on the branch
            base = run_command(["git", "show", f"{base_ref}:{path}"])
            problems += parity_ledger_writer.check_shard_text(path, head.stdout, base.stdout if base.returncode == 0 else "")
    except Exception:
        return []  # an uncertain check says nothing
    if not problems:
        return []
    return [f"pre-push: parity ledger: {line}" for line in problems] + [
        "pre-push: edit ledger entries with tools/parity_ledger_writer.py, which validates before it writes (CI will fail on these)."
    ]


_OPEN_TICKET = re.compile(rf"^{re.escape(posix(TICKETS))}/(?:todos|inprogress)/(?:.*/)?TCK-[^/]+\.md$")


def check_ticket_overlap(run_command=default_run_command, base_ref: str = "origin/main",
                         target: PushTarget = HERE) -> List[str]:
    """Check H: new or changed open-ticket files that overlap an open ticket they do not cite. Warn-only. A git failure or no ticket
    file says nothing; a scanner failure is named."""
    if not target.checked_out:
        return []  # the scanner reads the files on disk, which are not the pushed ref's
    try:  # the git side says nothing when uncertain, like every other check
        diff = run_command(["git", "diff", "--name-only", f"{base_ref}...{target.ref}"])
        if diff.returncode != 0:
            return []
        files = [str(target.path(p)) for p in diff.stdout.splitlines()
                 if _OPEN_TICKET.match(p) and target.path(p).is_file()]  # a file the branch deleted or moved has nothing to scan
        if not files:
            return []
    except Exception:
        return []
    try:  # the scanner side does not go quiet: a failed scan is a named warning, never a silent pass
        from tools.gate_checks import ticket_overlap_check

        roots = {} if target.directory is None else {
            f"{folder}_root": target.path(TICKETS / folder) for folder in ("todos", "inprogress")}
        lines, _counts = ticket_overlap_check.check_files(files, **roots)
    except Exception as exc:
        return [f"pre-push: overlap scan: ERROR the scanner failed: {type(exc).__name__}: {exc}"]
    return [f"pre-push: {line}" for line in lines]


_POST_COMMIT_SCRIPT = "tools/hooks/post-commit-reindex.sh"


def check_installed_post_commit_current(run_command=default_run_command, target: PushTarget = HERE) -> List[str]:
    """Check F (TCK-20261112-REGISTRY-REGEN-SKIPPED-BY-A-STALE-HOOK-OR-AN-UNTRACKED-DOC): the shared post-commit hook is a copy
    that only `make install-hooks` refreshes, so a stale copy keeps running a hook step that has since changed
    (the retired registry regeneration was one). Warn-only; no installed hook, or any error, says nothing."""
    try:
        common = run_command(["git", "rev-parse", "--git-common-dir"])
        if common.returncode != 0:
            return []
        installed = target.path(common.stdout.strip()) / "hooks" / "post-commit"
        if not installed.is_file():
            return []
        script = run_command(["git", "show", f"HEAD:{_POST_COMMIT_SCRIPT}"])
        if script.returncode != 0:
            return []
        if installed.read_text(encoding="utf-8") == script.stdout:
            return []
    except Exception:
        return []
    return [
        "pre-push: the installed post-commit hook differs from HEAD's tools/hooks/post-commit-reindex.sh, so it may run "
        "a retired step (the docs/REGISTRY.yaml regeneration fails once that file is ignored). Run `make install-hooks` to refresh it."
    ]


def run_all_checks(
    run_command=None,
    base_ref: str = "origin/main",
    tickets_root: Path = _DEFAULT_TICKETS_ROOT,
    target: PushTarget = HERE,
) -> List[str]:
    run_command = run_command or partial(default_run_command, cwd=target.directory)
    findings = []
    findings.extend(check_commit_subjects(run_command, base_ref, tickets_root, target=target))
    findings.extend(check_monitoring_shard_staged(run_command))
    findings.extend(check_squash_merged_finished(run_command, base_ref, target=target))
    findings.extend(check_ci_lanes(run_command, base_ref, target=target))
    findings.extend(check_installed_post_commit_current(run_command, target=target))
    findings.extend(check_parity_ledger_shards(run_command, base_ref, target=target))
    findings.extend(check_ticket_overlap(run_command, base_ref, target=target))
    return findings


_UNDETERMINED = ("pre-push: could not tell which directory and branch this push sends (variable, subshell, loop, `sh -c` or "
                 "several targets), so the pushed branch was not checked.")


def findings_for(command: str, cwd: str) -> List[str]:
    read = push_target.read_push(command, cwd)
    if read.kind in (push_target.NONE, push_target.DELETE):
        return []
    target = resolve_target(read) if read.kind == push_target.TARGET else None
    if target is None:  # only the installed hook is the same whatever is pushed
        return [_UNDETERMINED, *check_installed_post_commit_current()]
    return run_all_checks(target=target)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        command = payload.get("tool_input", payload).get("command", "")
        findings = findings_for(command, payload.get("cwd") or os.getcwd())
        if findings:
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": "\n".join(findings),
                }
            }))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
