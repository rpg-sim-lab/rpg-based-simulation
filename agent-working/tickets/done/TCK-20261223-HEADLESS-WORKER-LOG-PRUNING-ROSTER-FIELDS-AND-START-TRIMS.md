---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS
phase: done
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS

## Title
Headless workers, the parts left out of the second PR: prune old run logs, roster fields for disposable roles, a shorter start for workers

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Split on 2026-12-23 from TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS, which kept only its first items. No new scope: owner approval #1093 7865194672 (D4) and 7881373782.

## Scope
1. Remove the log folders of closed runs older than a set age; the run record stays, and each removal is logged with its size.
2. Roster fields `lifetime` and `phases` for a role that may run as a disposable worker, and the `max_sessions` check that goes with them.
3. A worker's SessionStart prints only what a one-step worker needs.
4. `wait --through-quiet`: keep waiting on a worker that is quiet but still running.
5. Worker rule on refused commands, made clearer (owner #1093 8062177695): a refused command may be repeated only in a form these rules already name; anything else is reported as `blocked`.
6. The start pack finds plan.md and test_plan.md in `stored_artifacts/`, where plans now live, and in `staging_artifacts/` for older tickets.

## Out of Scope
Flipping any role's `lifetime` or retiring a seat (TCK-20261219-SEAT-COMMS-GO-LIVE); .claude/settings.json; raising a worker limit; RPG or testing workers (each needs its own owner ask).

## Acceptance Criteria
1. Pruning never touches an open run, a run younger than the age, or the run record; one test each.
2. The roster validator rejects an unknown `lifetime` or phase.
3. A worker's SessionStart text is measured before and after, in tokens; an interactive seat's text is unchanged.
4. `wait --through-quiet` returns only when the run has ended.
5. The rule text in the pack says what scope item 5 says; one test.
6. A pack built with the plan in either folder holds it; with both, the stored one is used; one test.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS.

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS/

## Related Code Areas
tools/sessions/headless_*.py, tools/sessions/roster.py, tools/sessions/session_start_hook.py, registries/session_roles.yaml, tests/tools/

## Assumptions / Open Questions
- Not needed to close the epic (finish plan 2026-12-23); start it when real runs show which part is worth building.
- Pruning is a delete of run data: name the age and the paths in plan.md and get the planner's approval before the first real run.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Run logs grow without a limit, the roster cannot say that a role is disposable, and a worker pays for start text written for a long-lived seat.

## Approach
Four small additions to the existing headless commands.

## Revert Path
Revert the commit.

## Implementation Notes
Run 1 (build). All six items built.
- 1: `tools/sessions/headless_prune.py`, command `prune-logs`. A closed run whose status is `stalled` (timed out) is also kept: the plan says never a stalled run. Such logs are never pruned. No real `--apply` was run.
- 2: `lifetime` and `phases` in `roster.py`, checked in `validate.py` against `registries/headless/limits.yaml`. No role has them.
- 3: `session_start_hook.py`. The graphify link is still made for a worker; only its line is left out. A worker also keeps the second-live-holder and bindings-history notes (binding result).
- 3, AC3 measured by the planner (agent-working-planner-u24) on 2026-12-25 (the build run's own measurement command was refused): startup payload, empty temporary state root, no handover note. Before: 2547 characters, about 636 tokens. After: 1724 characters, about 431 tokens. Tokens are characters / 4. A real start before the change was longer, because it also printed the handover note.
- CI fix: the plan's words `seat`/`disposable` did not match two existing readers of `lifetime`; CI caught it. The values are now `long_lived` (default) and `per_ticket`, constants in `roster.py` that both readers use.
- 4: `wait --through-quiet`. 5: worker rule text. 6: the pack reads `stored_artifacts/` then `staging_artifacts/`.

## Test Summary
Light script, single files, all passing on the last run of each: `test_session_headless_{prune,runs,worker,end}.py`, `test_session_start_{worker,actionable,compact,handover_hook}.py`, `test_session_resolve_and_hook.py`, `test_session_roster.py`, `test_session_cards.py`, `test_session_agent_generator.py`, `test_agent_working_paths_guard.py`. Not run: ruff (no allow rule). Test job q653 at 6ddd63029 (`test_session_*.py` and the path guard only, so it missed the red test in `test_host_queue_approve.py`): 2116 passed, 2 skipped. After the CI fix, light script, all passing: `test_session_roster.py`, `test_host_queue_approve.py`, `test_stop_advisory.py`, `test_session_cards.py`, `test_session_agent_generator.py`, `test_session_headless_runs.py`, `test_agent_working_paths_guard.py`. The planner then ran all 44 files under `tests/tools` and `tests/static` that name a changed module, plus the path guard, at 676e487de: 2057 passed, 2 skipped.

## Files Changed
`tools/sessions/`: `headless_prune.py` (new), `headless_cli.py`, `headless_worker.py`, `session_start_hook.py`, `roster.py`, `validate.py`, `stop_advisory.py`, `host_queue/identity.py`. `tests/tools/`: `test_session_headless_prune.py` (new), `test_session_start_worker.py` (new), `test_session_headless_runs.py`, `test_session_roster.py`, `test_host_queue_approve.py`. `docs/guides/cross_session_messages.md`.

## Completion Summary
All six scope items are built. The first PR head was red in CI (the words of the roster field `lifetime`); that is fixed. AC3 numbers are the planner's measurement (Implementation Notes). No real `prune-logs --apply` was run; the planner does the first one. No role has `lifetime` or `phases`, and `start` does not read them yet. ruff was not run.
