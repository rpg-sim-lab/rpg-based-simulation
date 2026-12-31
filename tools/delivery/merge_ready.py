"""Check that a PR is ready to merge and print one verdict and the pinned merge command.

TCK-20261213-MERGE-READINESS-CHECK-PRINTS-ONE-VERDICT-AND-THE-PINNED-COMMAND. One line per check, then
`VERDICT: READY` with the `gh pr merge ... --match-head-commit <sha>` command, or `VERDICT: NOT READY (<checks>)`.
The command is printed, never run. A check that could not run fails. `ahead-behind` and `owner-text` are information
only. The one write is `git fetch -q origin main <branch>`. Nothing calls this automatically: it is not a gate.

Exit 0 READY, 1 NOT READY, 2 usage or internal error.

    python3 -B tools/delivery/merge_ready.py --pr N [--approved-head SHA]
    python3 -B tools/delivery/merge_ready.py --own-diff-hash BASE HEAD

`--own-diff-hash` prints the sha256 of the own diff: `BASE...HEAD` without docs/REGISTRY.yaml and the monitoring
shards, the two paths a merge of main rewrites on its own. If main and the branch touch the same file and main is then
merged in, blob ids and context lines shift and since-approved reports CHANGED with no own edit: it fails closed.
`github-mergeable` is GitHub's own answer and has the last word over `merge-tree`: local git follows a renamed ticket and
merges where GitHub reports a conflict (#1338). merge-tree stays because it names the conflicting files.
since-approved also passes when every path changed since the approved head is one that closing the PR's own tickets
(its `Closes:` line) writes; a close commit plus a merge of main is neither case and fails closed.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple, Optional

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.append(str(_REPO_ROOT))
from tools.agent_working_paths import (  # noqa: E402
    AGENT_MONITORING,
    STAGING_ARTIFACTS,
    STORED_ARTIFACTS,
    TICKETS,
    posix,
)
from tools.delivery.pr_body_lint import find_attribution  # noqa: E402
from tools.delivery.pr_status import (  # noqa: E402
    CommandResult,
    CommandRunner,
    _gh_json,
    _git,
    compute_pr_status,
)
from tools.delivery.verify_record import (  # noqa: E402
    HEAD_RE,
    MERGE_TREE_DRIVER_FLAG,
    Options,
    base_lines,
    merge_tree_line,
)
from tools.sessions.classify import is_governing_path  # noqa: E402

BASE_BRANCH = "main"
BASE_REF = "origin/main"
# `top` anchors every pathspec at the repository root: without it a run from a subfolder hashes only that subfolder.
OWN_DIFF_PATHSPECS = (":(top)", ":(top,exclude)docs/REGISTRY.yaml",
                      f":(top,exclude){posix(AGENT_MONITORING / 'data')}")
PR_FIELDS = "number,state,isDraft,headRefOid,headRefName,baseRefName,body"
# A plain text merge, which is what GitHub does with docs/REGISTRY.yaml. An empty driver cannot run, so git calls the
# file conflicted even where the text merges cleanly (planner ruling 12-14).
TEXT_MERGE_DRIVER_FLAG = "merge.registry-regen.driver=git merge-file %A %O %B"
GITHUB_MERGE_FIELDS = "headRefOid,mergeable,mergeStateStatus"
# GitHub computes `mergeable` on demand: the first read after a push or a new main commit is often UNKNOWN.
MERGEABLE_READS = 5
MERGEABLE_WAIT_S = 3.0
PASS, FAIL, INFO = "PASS", "FAIL", "INFO"
_CLOSES_LINE_RE = re.compile(r"^Closes:(.*)$", re.MULTILINE)
_TICKET_ID_RE = re.compile(r"TCK-\d{8}-[A-Z0-9-]+")


class Check(NamedTuple):
    """One printed line; `state` is PASS, FAIL or INFO."""

    name: str
    state: str
    detail: str


def run_bytes_exact(cmd: list, timeout: int = 60) -> CommandResult:
    """`pr_status.default_run_command` without newline translation: stdout re-encodes to the exact bytes."""
    try:
        done = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return CommandResult(1, "", str(exc))
    return CommandResult(done.returncode, done.stdout.decode("utf-8", "surrogateescape"),
                         done.stderr.decode("utf-8", "replace"))


def own_diff_hash(run: CommandRunner, base: str, head: str) -> tuple:
    """(sha256 of the own diff, error). `--full-index` keeps the blob ids, and so the hash, independent of repo size."""
    out, err = _git(run, ["diff", "--full-index", "--no-color", "--no-ext-diff", "--no-textconv",
                          f"{base}...{head}", "--", *OWN_DIFF_PATHSPECS])
    if err is not None:
        return None, err
    if not out:
        # Two empty diffs hash alike, so a pathspec that matches nothing would read as "unchanged".
        return None, "own diff is empty"
    return hashlib.sha256(str(out).encode("utf-8", "surrogateescape")).hexdigest(), None


def _names(run: CommandRunner, args: list) -> tuple:
    out, err = _git(run, ["diff", "--name-only", *args])
    return ([] if err is not None else [n for n in str(out).splitlines() if n]), err


def _pr_check(pr: dict) -> Check:
    state, draft, base = pr.get("state"), pr.get("isDraft"), pr.get("baseRefName")
    good = state == "OPEN" and draft is False and base == BASE_BRANCH
    return Check("pr", PASS if good else FAIL, f"#{pr.get('number')} {state}, draft={draft}, base={base}")


def _head_check(run: CommandRunner, head: str, branch: str) -> Check:
    out, err = _git(run, ["ls-remote", "origin", f"refs/heads/{branch}"])
    if err is not None:
        return Check("head", FAIL, f"NOT CHECKED: {err}")
    words = (out or "").split()
    tip = words[0] if words else None
    good = bool(HEAD_RE.match(head)) and tip == head
    return Check("head", PASS if good else FAIL, f"PR head {head or '(none)'}, origin/{branch} is {tip or '(absent)'}")


def _ci_check(run: CommandRunner, number: str, head: str) -> Check:
    status = compute_pr_status(pr=number, run_command=run)
    verdict, sha = status.get("verdict"), status.get("head_sha")
    good = verdict == "GREEN" and sha == head
    note = "" if sha == head else f" (checked {sha}, not the PR head)"
    skipped = [n for n in status.get("context_notes") or [] if n.startswith("superseded, skipped:")]
    tail = "".join(f"; {n}" for n in skipped)
    return Check("ci", PASS if good else FAIL, f"{verdict}{note}: {status.get('reason')}{tail}")


def _merge_tree_check(run: CommandRunner, head: str) -> Check:
    def text_merge(cmd: list) -> CommandResult:
        return run([TEXT_MERGE_DRIVER_FLAG if arg == MERGE_TREE_DRIVER_FLAG else arg for arg in cmd])

    line = merge_tree_line(text_merge, Options(head=head, base=BASE_REF))
    good = line.ok and line.text.startswith("merge-tree clean")
    return Check("merge-tree", PASS if good else FAIL, line.text.split(" (executed: ")[0])


def _github_mergeable_check(run: CommandRunner, number: str, head: str) -> Check:
    """GitHub's `mergeable` for this head. `mergeStateStatus` is only shown: BLOCKED is a missing review, not a conflict."""
    detail = ""
    for attempt in range(MERGEABLE_READS):
        if attempt:
            time.sleep(MERGEABLE_WAIT_S)
        answer, err = _gh_json(run, ["pr", "view", number, "--json", GITHUB_MERGE_FIELDS])
        if err is not None or not isinstance(answer, dict):
            return Check("github-mergeable", FAIL, f"NOT CHECKED: {err or 'gh pr view returned no object'}")
        seen, state = answer.get("headRefOid"), answer.get("mergeable")
        if seen != head:
            return Check("github-mergeable", FAIL, f"NOT CHECKED: the PR head is now {seen}, not {head}")
        detail = f"GitHub says {state}, mergeStateStatus={answer.get('mergeStateStatus')}"
        if state in ("MERGEABLE", "CONFLICTING"):
            return Check("github-mergeable", PASS if state == "MERGEABLE" else FAIL, detail)
    return Check("github-mergeable", FAIL, f"NOT CHECKED: {detail} after {MERGEABLE_READS} reads; run it again")


def _closed_ids(body: Optional[str]) -> list:
    return [i for line in _CLOSES_LINE_RE.findall(body or "") for i in _TICKET_ID_RE.findall(line)]


def _is_close_path(path: str, ticket_ids: list) -> bool:
    """A path that closing one of the PR's own tickets writes; the folder part of a ticket path is free."""
    if path in ("docs/REGISTRY.yaml", posix(TICKETS / "working_log.csv")):
        return True
    if path.startswith(f"{posix(AGENT_MONITORING / 'data')}/"):
        return True
    in_tickets = path.startswith((f"{posix(TICKETS / 'inprogress')}/", f"{posix(TICKETS / 'done')}/"))
    return any((in_tickets and path.endswith(f"/{i}.md"))
               or path.startswith((f"{posix(STAGING_ARTIFACTS / i)}/", f"{posix(STORED_ARTIFACTS / i)}/"))
               for i in ticket_ids)


def _since_approved_check(run: CommandRunner, head: str, approved: Optional[str], ticket_ids: list) -> Check:
    if not approved:
        return Check("since-approved", INFO, "not checked (no --approved-head)")
    old, old_err = own_diff_hash(run, BASE_REF, approved)
    new, new_err = own_diff_hash(run, BASE_REF, head)
    if old_err or new_err:
        return Check("since-approved", FAIL, f"NOT CHECKED: {old_err or new_err}")
    # Both sides of a move are listed: a file moved out of the reviewed code is not a close path.
    names, err = _names(run, ["--no-renames", "--no-relative", approved, head])
    changed = f"NOT CHECKED: {err}" if err else (", ".join(names) or "none")
    if old != new and not err and names and all(_is_close_path(n, ticket_ids) for n in names):
        return Check("since-approved", PASS, f"only close paths changed since {approved}: {changed}")
    same = "own diff unchanged" if old == new else f"own diff CHANGED ({old} -> {new})"
    return Check("since-approved", PASS if old == new else FAIL, f"{same}; files changed since {approved}: {changed}")


def _stacked_check(run: CommandRunner, branch: str) -> Check:
    data, err = _gh_json(run, ["pr", "list", "--base", branch, "--state", "open", "--json", "number"])
    if err is not None:
        return Check("stacked", FAIL, f"NOT CHECKED: {err}")
    if data:
        return Check("stacked", FAIL, f"open PR(s) based on {branch}: "
                     f"{', '.join('#' + str(p.get('number')) for p in data)}; retarget first")
    return Check("stacked", PASS, f"no open PR is based on {branch}")


def _body_check(body: Optional[str]) -> Check:
    hits = find_attribution(body)
    if hits:
        return Check("body", FAIL, f"attribution in the PR body: {' | '.join(hits)}")
    return Check("body", PASS, "no attribution trailer or session URL")


def check_pr(number: str, approved: Optional[str], run: CommandRunner) -> tuple:
    """(checks, head sha, owner-text files). Raises RuntimeError when the PR itself cannot be read."""
    pr, err = _gh_json(run, ["pr", "view", number, "--json", PR_FIELDS])
    if err is not None or not isinstance(pr, dict):
        raise RuntimeError(err or "gh pr view returned no object")
    head, branch = pr.get("headRefOid") or "", pr.get("headRefName") or ""
    _, fetch_err = _git(run, ["fetch", "-q", "origin", BASE_BRANCH, branch])

    checks = [_pr_check(pr), _head_check(run, head, branch), _ci_check(run, number, head)]
    owner_text: list = []
    if fetch_err is None and HEAD_RE.match(head):
        ahead = base_lines(run, Options(head=head, base=BASE_REF))[1]
        checks.append(Check("ahead-behind", INFO, ahead.text.split(" (executed: ")[0]))
        checks.append(_merge_tree_check(run, head))
        checks.append(_since_approved_check(run, head, approved, _closed_ids(pr.get("body"))))
        files, files_err = _names(run, [f"{BASE_REF}...{head}"])
        owner_text = [f for f in files if is_governing_path(f)]
        owner_detail = f"NOT CHECKED: {files_err}" if files_err else (", ".join(owner_text) or "none")
    else:
        # Without a fresh origin/main a local comparison could read an old base as ready.
        reason = f"NOT CHECKED: {fetch_err or 'the PR head is not a full sha'}"
        checks.append(Check("ahead-behind", INFO, reason))
        checks.append(Check("merge-tree", FAIL, reason))
        checks.append(Check("since-approved", FAIL if approved else INFO,
                            reason if approved else "not checked (no --approved-head)"))
        owner_detail = reason
    checks.append(_github_mergeable_check(run, number, head))
    checks += [_stacked_check(run, branch), _body_check(pr.get("body")), Check("owner-text", INFO, owner_detail)]
    return checks, head, owner_text


def render(number: str, checks: list, head: str, owner_text: list) -> tuple[list, int]:
    """(printed lines, exit code)."""
    lines = [f"{c.name}: {c.state} - {c.detail}" for c in checks]
    failed = [c.name for c in checks if c.state == FAIL]
    verdict = f"VERDICT: NOT READY ({', '.join(failed)})" if failed else "VERDICT: READY"
    if owner_text:
        verdict += f"; owner-text files: {', '.join(owner_text)}; cite the owner's comment id on the approvals issue in the merge ask"
    lines.append(verdict)
    if not failed:
        lines.append(f"gh pr merge {number} --squash --match-head-commit {head}")
    return lines, 1 if failed else 0


def main(argv: Optional[list] = None, run_command: CommandRunner = run_bytes_exact) -> int:
    """CLI entry: 0 READY, 1 NOT READY, 2 usage or internal error."""
    parser = argparse.ArgumentParser(
        prog="merge_ready.py",
        description="Check a PR and print one verdict and the pinned merge command. The command is never run. "
                    "Exit 0 READY, 1 NOT READY, 2 usage or internal error.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pr", type=int, help="PR number to check")
    mode.add_argument("--own-diff-hash", nargs=2, metavar=("BASE", "HEAD"),
                      help="print the sha256 of BASE...HEAD without docs/REGISTRY.yaml and monitoring shards")
    parser.add_argument("--approved-head", help="full 40-character sha that was reviewed; the own diff must be unchanged")
    args = parser.parse_args(argv)
    if args.approved_head and (args.pr is None or not HEAD_RE.match(args.approved_head)):
        parser.error("--approved-head goes with --pr and takes the full 40-character lowercase hex sha")
    try:
        if args.own_diff_hash:
            digest, err = own_diff_hash(run_command, *args.own_diff_hash)
            if err is not None:
                raise RuntimeError(err)
            print(digest)
            return 0
        number = str(args.pr)
        checks, head, owner_text = check_pr(number, args.approved_head, run_command)
        lines, code = render(number, checks, head, owner_text)
    except Exception as exc:  # noqa: BLE001 - exit 2 is the contract for an internal error
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
