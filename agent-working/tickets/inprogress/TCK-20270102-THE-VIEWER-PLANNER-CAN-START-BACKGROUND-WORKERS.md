---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS
phase: open
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS

## Title
The viewer can be built by background workers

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
files 24; src 0; layers 1

## Request Summary
The owner opened the first two build tickets of the Godot viewer (rpg-private#2 8303924550) and wants background workers in every domain that builds (rpg-private#2 8282545724). The viewer had no worker role, no grant and no command with which a worker may run Godot.

## Scope
1. Role `viewer-implementer` (background workers only, host ubuntu), its settings file, card and worktree entry.
2. Grant for `viewer-planner`: start one worker at a time and end its own worker's merged, clean worktree, on the same terms as the other planners.
3. `tools/sessions/worker_godot.sh`: the Godot tests, or one script of the Godot project, on a virtual screen with a memory cap, and its lines in the worker rules for ubuntu.
4. Time limit: import and tests share one limit under the ten minutes of the worker's own call, and an engine that ignores the first signal is killed.
5. A script error during the import fails the run.
6. The owner rules of 2027-01-02 that waited for this seat: five rows on the two rules pages, and the two guides that one of them changes.

## Out of Scope
Ownership of `viewer/**` (ticket 1's PR), a CI job for Godot, a worker on u24, any change to other roles' limits.

## Acceptance Criteria
- `viewer-planner` holds the grant, the two viewer designers do not; the validator reports no finding.
- Only a viewer worker may call `worker_godot.sh`; the script refuses every path outside `res://test` and `res://tools`.
- A run counts as good only when at least one test ran (or the script ended with 0) and no script error was printed.
- Import and run together end before the worker's call does.
- The script works with the real engine in the worker's sandbox on ubuntu.

## Related Tickets
- TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
- TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT

## Related Docs
- docs/guides/cross_session_messages.md
- docs/guides/delivery_process.md
- docs/guidelines/session_roles/domains/viewer.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS/

## Related Code Areas
registries/session_roles.yaml, registries/session_authority.yaml, registries/headless/, tools/sessions/

## Assumptions / Open Questions
`headless_cli start` reads the limits of main, so a full worker run is possible only after the merge; the first run of viewer ticket 1 is that proof.

## Durable state, lifecycle and clocks
none

## Problem
The owner opened the building of the viewer, but no background worker could build it: there was no role, no right to start one and no way for a worker to run Godot.

## Approach
Role, grant and settings copy the other ubuntu workers and differ by one allowed command. That command wraps the engine, because Godot and gdUnit4 end with 0 when a script does not parse or no test was found.

## Revert Path
Revert the commit. Nothing else reads the role, the grant or the script.

## Implementation Notes
Draft by lead-planner (branch `lead-viewer-background-worker`), finished by agent-working-planner-u24 from the brief of agent-working-designer-u24. The draft gave the import and the tests nine minutes each, up to eighteen together, while the worker's call ends after ten.

## Test Summary
see the close

## Files Changed
see the close

## Completion Summary
see the close
