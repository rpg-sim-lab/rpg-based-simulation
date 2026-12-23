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

## Out of Scope
Log pruning, roster fields `lifetime` and `phases`, `max_sessions`, SessionStart trims for workers, `wait --through-quiet` (a follow-up the planner files); function cards, flipping `lifetime`, retiring seats (TCK-20261219-SEAT-COMMS-GO-LIVE); any .claude/settings.json, CLAUDE.md, registries/headless or session_authority.yaml change.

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
- The registry entry is not written: until the owner's entry is on main, every real `end` refuses at the first check.

## Test Summary
- Light job, three headless test files: 80 passed (`test_session_headless_end.py` is new; scratch repository, fake `gh`).
- Light job, the other tests/tools files naming the SessionStart hook: 238 passed.

## Files Changed
`tools/sessions/headless_end.py` (new), `tools/sessions/headless_cli.py`, `tools/sessions/session_start_hook.py`, `tests/tools/test_session_headless_end.py` (new), `docs/guides/cross_session_messages.md`.

## Completion Summary
`end` and the planner's open-run lines are in place; `end` stays unusable until the owner's authority entry is on main.
