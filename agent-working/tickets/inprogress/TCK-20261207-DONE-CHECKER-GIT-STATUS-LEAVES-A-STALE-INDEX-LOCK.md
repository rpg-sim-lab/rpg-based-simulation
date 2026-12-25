---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261207-DONE-CHECKER-GIT-STATUS-LEAVES-A-STALE-INDEX-LOCK
phase: open
date: 2026-12-07
tags: [delivery, process-improvement]
---

# TCK-20261207-DONE-CHECKER-GIT-STATUS-LEAVES-A-STALE-INDEX-LOCK

## Title
done_checker's git status stops leaving a stale index.lock when it times out

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Finding from rpg-planner (2026-12-07). The lead asked that a ticket exist. Lane B's worktree git dir `.git/worktrees/three-view-review/` held a 0-byte `index.lock`. Its mtime was 15:17:39 +07, one second after the closure step's .out and during `done_checker_static.py`'s run, whose .out ends at 15:18:06. No git process held it. It blocked `git add`, and removing it needed the owner's yes (#1045 7476519434). Suspected cause (inspected, not reproduced): `done_checker_static.py` about l.618-628 runs `git status --porcelain` with `timeout=10`. `git status` takes `index.lock` to refresh the index, and `subprocess.run`'s timeout kills git mid-refresh, leaving the lock behind. The worktree is on a large repo with a slow disk.

## Scope
- Run that call as `git --no-optional-locks status --porcelain`. It never takes the lock, and tools/registry_cache.py uses the same form.
- Check every other `subprocess` git call under tools/gate_checks/ and tools/agent-monitoring/ for a lock-taking command (status, diff without --no-index, add, commit). Apply the same flag to read-only ones, and list them in the ticket.
- Keep the fail-open behaviour (a timeout still returns an empty set).

## Out of Scope
- Raising the timeout alone. That shortens the window but still leaves a lock on kill.
- Removing existing stale locks. Each removal is an owner delete.

## Acceptance Criteria
1. The done_checker `git status` call carries `--no-optional-locks`. A test pins the argv.
2. A test with a stubbed `subprocess.run` that raises `TimeoutExpired` shows the fail-open result is unchanged.
3. The audit list of other git calls is in Implementation Notes, each marked changed or already safe.

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (registry_cache already uses --no-optional-locks)

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
- tools/gate_checks/done_checker_static.py
- tests/tools/test_done_checker_static.py

## Assumptions / Open Questions
- Not reproduced. The cause is inferred from the mtime and the timeout path; the fix is safe either way, since read-only status has no need for the lock.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A timed-out `git status` inside the done checker can leave `index.lock` behind, which blocks the next `git add` until someone deletes it.

## Approach
Use `--no-optional-locks` on read-only git calls in the close tools.

## Revert Path
Revert the PR; the call takes the optional lock again.

## Implementation Notes

Audit of the git subprocess calls under tools/gate_checks/ and tools/agent-monitoring/ (found by `git grep`).

Changed (`--no-optional-locks` added):
- `done_checker_static.py` `_git_status_touched_paths`: `status --porcelain` (the reported call).
- `doc_drift_pilot.py` `git_status_docs`: `status --porcelain -- docs/`.
- `gate_cli.py` `_touched_ledger_lines`: `status --porcelain -- docs/parity_ledger/`.
- `changed_files.py` `derive_changed_files`: `diff --name-only <start_sha> --` (against the working tree).
- `arch_verify_read_check.py` `changed_test_sources`: the `working-tree` diff against `HEAD`.

Already safe (no index refresh, or no flag needed):
- `arch_verify_read_check.py`: `ls-files`, and the `committed` diff (`base...HEAD`, two commits).
- `done_checker_static.py`: `_git_lines` callers (`merge-base`, `ls-tree` and other reads), `log --name-only`.
- `gate_cli.py` imports `_git` from `changed_files.py`; its only other use is the status call above.
- `changed_files.py`: `ls-files`.
- `doc_drift.py` `GitTree.git`: `rev-parse`, `ls-tree`, `log`, and `diff` between a base commit and a ref.
- `historical_doc_edits.py` `_git`: `diff base head` (two commits), `show`.
- `post_close_check.py` `_git`: `merge-base`, `diff merge_base...head`, `ls-tree`.
- `closure_view.py` `_git`: `ls-tree`, `show`, `log`.
- `main_integrity_report.py` `_git`: `rev-parse`, `ls-tree`, `show`.
- `monitoring_store_compare.py`: `worktree list`, `for-each-ref`, `cat-file`.
- `cited_evidence_advisory.py` `_git`: `check-ignore`, `ls-files`.
- `docs_search.py`, `docs_search_replay.py`: `ls-tree`, `show`, `cat-file`, `rev-parse`.
- `ci_workflow_test_coverage.py`, `tools_orphan_check.py`: `ls-files`.
- `bash_command_mix.py`, `closure_record.py`, `close_ticket.py`, `context_pilot_report.py`, `gate_verdicts.py`, `session_layer_report.py`, `token_report_metrics.py`, `week_close.py`: `rev-parse`, `ls-tree`, `show`, `merge-base` or `log`.

No `add` or `commit` call was changed.

Not verified: that `--no-optional-locks` also stops the index refresh of `git diff` (git documents it for optional
operations such as `status`). The flag is applied to the two working-tree diffs as ruled; a probe in a scratch repo was
refused, so those two calls may still take `index.lock`. Neither has a timeout that would kill git.

## Test Summary

Light script over tests/tools and tests/static/test_ci_narrow_path_filtered_jobs.py files naming a changed module:
1103 passed. New: `test_status_touched_paths_takes_no_optional_lock` (argv pin) and
`test_status_touched_paths_fails_open_on_timeout`. No existing test pinned a changed argv.
Not run: ruff; tests naming these modules under tests/unit, tests/codebase, tests/simulation_quality and
tests/agent_orchestration_claude_adapter (outside the light script's directories).

## Files Changed

- tools/gate_checks/done_checker_static.py
- tools/gate_checks/doc_drift_pilot.py
- tools/gate_checks/gate_cli.py
- tools/gate_checks/changed_files.py
- tools/agent-monitoring/arch_verify_read_check.py
- tests/tools/test_done_checker_static.py
- this ticket

## Completion Summary
