---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET
phase: open
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Title
Workers get the checks they need, a fix run may start on a closed ticket with an open PR, and any refused command stops the run

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner #1093 8084093300: three worker fixes, then a two-day trial with one worker per domain on both hosts. This ticket is fixes (a) and (c), the refused-command rule (8066747749) and a start guide for planners.

## Scope
1. One ready queue kit that runs ruff, mypy, pytest paths or one committed measurement script at an exact sha.
2. Worker rules: ruff has an allowed form; other checks go through the kit; after any refused command the worker stops and reports.
3. A `fix` run may start on a ticket in `done/` when the branch has an open PR.
4. A one-page start guide for planners.
5. Permission files and start grants (the planner writes them; the owner sees the diff first).
6. A test script for ubuntu, which has no host queue, and check commands per host in the start pack.

## Out of Scope
Any change to .claude/settings.json or CLAUDE.md; approving queue jobs; retiring a seat.

## Acceptance Criteria
1. The kit refuses a bad path, a moved sha and an empty request; it prints one VERDICT line and fails when any part fails.
2. The kit's checks run confined: they cannot write outside their job folder.
3. A fix run starts on a closed ticket with an open PR; a build run, a merged PR and no PR are refused; one test each.
4. The pack says a worker stops after any refused command, and the old sentence is gone from code, guide and tests.
5. The ubuntu test script refuses options, paths outside tests/, and a second run at once; it removes only its own folder.
6. The guide fits one page and names every thing a planner needs before a first worker.

## Related Tickets
TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER; TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET/

## Related Code Areas
tools/sessions/headless_*.py, tools/sessions/host_queue/, registries/headless/, registries/session_authority.yaml, docs/guides/, tests/tools/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Planners do the worker's checks by hand, a red PR on a closed ticket is fixed by hand, and the rule text on main is looser than the owner's rule.

## Approach
A queue kit for all heavier checks, a narrow second place to find the ticket, corrected text.

## Revert Path
Revert the commit.

## Implementation Notes
- Kit: `worker_check_kit.sh`; job folder is the one holding the kit copy, only its `work/` is writable in the sandbox, so
  the checks cannot touch `kit.sh`, the logs or the queue. "Moved sha": `HEAD_WANT` must be a full 40-character commit of
  the repository and the checkout must be at it.
- **Deviation (needs review):** the planner-path reader (`classify.py`) refused `pytest` behind `bwrap`, so the planner
  could not have approved the kit. `classify.py` now reads `bwrap` as a wrapper (known options then `--`, else refused)
  and judges the inner command. This also detects rpg-only commands behind `bwrap`, which were missed before. The inner
  command is `python3` with `PY`'s folder first on `PATH`, because a variable command word is refused.
- Rules: common lines in `WORKER_RULES`, host lines from `limits.yaml` `check_rules`. The "do not quote refused
  commands" line stays, reworded: the report call still matches the deny rules.
- Closed ticket: `build_pack` reads `done/` for phase `fix`; `headless_cli start` requires an open PR (`gh`).
- A missing shared writable path refuses the start (`require_host_paths`), except a `.lock` file that is created.

## Test Summary
Light script, this worktree: kit, reader, headless runs/worker/sandbox/end and path-guard tests passed (184 and 154,
overlapping); host queue, session, settings-rule and doc-drift files 834 passed, 1 skipped. Not run: ruff, mypy, a real
queue job, a real worker run, the remaining test files that only mention a changed name, `make knowledge-index-update`.

## Files Changed
- `tools/sessions/host_queue/worker_check_kit.sh`, `tools/sessions/worker_tests.sh` (new)
- `tools/sessions/host_queue/classify.py`
- `tools/sessions/headless_worker.py`, `headless_supervisor.py`, `headless_sandbox.py`, `headless_cli.py`
- `docs/guides/cross_session_messages.md`, `docs/guides/host_queue.md`
- `tests/tools/test_worker_check_kit.py` (new), `test_host_queue_classify.py`, `test_session_headless_runs.py`,
  `test_session_headless_worker.py`, `test_session_headless_sandbox.py`

## Completion Summary
