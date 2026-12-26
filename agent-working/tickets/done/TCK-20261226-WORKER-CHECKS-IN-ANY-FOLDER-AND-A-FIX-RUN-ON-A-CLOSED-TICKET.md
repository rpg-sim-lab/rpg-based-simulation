---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Title
Workers get the checks they need, a fix run may start on a closed ticket with an open PR, and any refused command stops the run

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner #1093 8084093300: three worker fixes, then a trial (one day, 8084210641) with one worker per domain on both hosts. This ticket is fixes (a) and (c), the refused-command rule (8066747749) and a start guide for planners.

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
- **Review change:** approval read only the kit's text, so any planner could have approved a `MEASURE_WANT` job. `approve.py`
  now counts such a job as a measurement (#1093 7921008571): rpg-planner approves it, and plain jobs wait for it.
- The new start grants made two planner role cards exceed the card budget; repeated words in the shared planner card text were
  shortened, with no change of meaning and no budget raise.
- A missing shared writable path refuses the start (`require_host_paths`), except a `.lock` file that is created.

## Test Summary
Light script, this worktree: kit, reader, headless runs/worker/sandbox/end and path-guard tests passed (184 and 154,
overlapping); host queue, session, settings-rule and doc-drift files 834 passed, 1 skipped. After the review change below, the 30
related test files gave 1,191 passed, 1 skipped. ruff has no new finding in the tools files; test files keep the usual
missing-annotation findings. mypy not run. **The kit has not run on the live queue**: main's approval code cannot read
it until this is merged; the planner installs it and runs one job before the first trial worker.

## Files Changed
- `tools/sessions/host_queue/worker_check_kit.sh`, `tools/sessions/worker_tests.sh` (new)
- `tools/sessions/host_queue/classify.py`, `approve.py`
- `registries/headless/` (four permission files, `limits.yaml`), `registries/session_authority.yaml`
- `docs/guidelines/session_roles/functions/planner.md` and the generated planner cards
- `tools/sessions/headless_worker.py`, `headless_supervisor.py`, `headless_sandbox.py`, `headless_cli.py`
- `docs/guides/cross_session_messages.md`, `docs/guides/host_queue.md`
- `tests/tools/test_worker_check_kit.py` (new), `test_host_queue_approve.py`, `test_host_queue_classify.py`, `test_session_headless_runs.py`,
  `test_session_headless_worker.py`, `test_session_headless_sandbox.py`

## Completion Summary
Workers have an allowed form for ruff, and on u24 a queue kit for other test folders, mypy and one measurement; ubuntu has its
own test script. A fix run may start on a closed ticket with an open PR, any refused command ends the run, and the start guide
names who may stop the trial, what is critical and the stop command.
