---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS
phase: done
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

## Title
Headless workers, second PR: `end` removes a finished worker's worktree only when every check passes, and a planner's SessionStart names its open runs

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
files 8; src 0; layers 1

## Request Summary
Split from TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE at its plan review (2026-12-22). No new scope: owner approval #1093 7865194672 (D4) and 7881373782. Filed by agent-working-planner-u24, which narrowed this ticket on 2026-12-23 to the first three items.

## Scope
1. `headless_cli end <ticket>`: removes a per-ticket worktree only when every run is closed, the PR is merged at the worktree's HEAD and `git status --porcelain` holds nothing but monitoring shards, whose unsaved rows are first carried to the caller's shard. Never `--force`; it names the failed check and changes nothing.
2. The entry that allows it, read from registries/session_authority.yaml on origin/main (the entry itself is an owner item and is not part of this change).
3. The planner's SessionStart output names its open runs and the `wait` command.
4. Added after the owner's confirmation (#1093 7979768343): `start` requires the caller's `start_headless_worker` grant on origin/main, `--planner` equal to the caller, limits read from origin/main and never raised; the confirmed literal entry is added to registries/session_authority.yaml.

## Out of Scope
Log pruning, roster fields `lifetime` and `phases`, `max_sessions`, SessionStart trims for workers, `wait --through-quiet` (a follow-up the planner files); function cards, flipping `lifetime`, retiring seats (TCK-20261219-SEAT-COMMS-GO-LIVE); any .claude/settings.json, CLAUDE.md, registries/headless change, any authority text beyond the confirmed entry; the .claude/settings.json allow line (not approved).

## Acceptance Criteria
1. `end` refuses, and changes nothing, for each failed check (one test each) and when `gh` cannot be read.
2. `end` with all checks passing removes only that ticket's worktree and keeps the branch.
3. SessionStart prints a planner's open runs, and nothing when there are none.
4. `end` refuses unless origin/main's authority file grants the action to the caller with an owner comment id.

## Related Tickets
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE (first; this waits for its merge), TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261219-SEAT-COMMS-GO-LIVE

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None yet: the parent ticket's plan.md (sections 3 and 4).

## Related Code Areas
tools/sessions/, registries/session_roles.yaml, registries/session_authority.yaml

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change. Run records are defined by the parent ticket.

## Problem
Finished per-ticket worktrees would pile up, and after a /clear a planner would not be told of a run in progress.

## Approach
Add the end command and the reminder on top of the first PR's run records.

## Revert Path
Revert the PR; worktrees are then removed by hand as today.

## Implementation Notes
- `tools/sessions/headless_end.py`; verb `end` in `headless_cli`; `open_run_lines` in the SessionStart hook (planner function only, fail-open).
- Choices the request did not fix: the worktree is the newest run's; an open PR on the branch refuses even beside a merged one; `end` fetches origin/main before reading the grant and refuses if the fetch fails; a headless worker is refused outright.
- Ignored files that may go with the worktree are a short named list in the module (caches, generated copies, session-hook state); anything else, for example `data/runs/` or `tmp/`, refuses.
- The registry entry is the owner-confirmed text of #1093 7979768343; until it is on main, every real `start` and `end` refuses.
- The planner card went to 466 tokens against 456, so the agent-working domain line was shortened (planner's choice; old wording kept in the domain file). Regenerated cards: `tools/sessions/cards/session-agent-working-{designer,implementer,planner}.md` and their `-u24` twins.
- These are checks of the `start` command, not a sandbox: the supervisor can still be run directly by anyone who may run `python3`.

## Test Summary
- After part B: `tests/tools/test_session_*.py` and `test_ci_workflow_test_coverage.py`, 1400 passed (light job); session validator 0 findings.
- Light job, three headless test files: 80 passed (`test_session_headless_end.py` is new; scratch repository, fake `gh`).
- Light job, the other tests/tools files naming the SessionStart hook: 238 passed.
- At ae141c29f (main merged in): `tests/tools/test_session_*.py` 1368 passed and `test_ci_workflow_test_coverage.py` 32 passed, 1400 in all (light job).

## Files Changed
`tools/sessions/headless_end.py` (new), `tools/sessions/headless_cli.py`, `tools/sessions/session_start_hook.py`, `tests/tools/test_session_headless_end.py` (new), `docs/guides/cross_session_messages.md`, `registries/headless/limits.yaml`, `registries/session_authority.yaml`, `tools/sessions/headless_supervisor.py`, `tools/sessions/headless_worker.py`, `tests/tools/test_session_headless_runs.py`, `tests/tools/test_session_headless_worker.py`, `tools/sessions/cards/session-agent-working-{designer,implementer,planner}.md` and their `-u24` twins, `docs/guidelines/session_roles/domains/agent-working.md`.

## Completion Summary
`end` and the planner's open-run lines are in place; `end` stays unusable until the owner's authority entry is on main.
