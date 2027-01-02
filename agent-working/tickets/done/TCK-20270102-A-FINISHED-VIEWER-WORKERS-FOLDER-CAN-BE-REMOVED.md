---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-A-FINISHED-VIEWER-WORKERS-FOLDER-CAN-BE-REMOVED
phase: done
date: 2027-01-02
tags: [ai, process-improvement]
---

# TCK-20270102-A-FINISHED-VIEWER-WORKERS-FOLDER-CAN-BE-REMOVED

## Title
The folder of a finished viewer worker can be removed again

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Reported by viewer-planner after #1567 was merged: `headless_cli end` refuses every viewer worktree.

## Scope
`headless_cli end` lets these ignored files go with the worktree: `viewer/.godot/`, `viewer/art/export/`, and the `.uid` and `.import` files that the engine writes beside the add-on gdUnit4.

## Out of Scope
- Any other ignored file under `viewer/`: it still refuses.
- A worker that cannot write into its pack folder, and a start that is refused while the seat's own role cards differ from main. Both have a workaround.

## Acceptance Criteria
- A merged worktree that holds these files is removed; a test fails without the repair.
- Another ignored file under `viewer/` still refuses.

## Related Tickets
- TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS
- TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS

## Related Docs
- docs/guides/cross_session_messages.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/sessions/

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
`headless_cli end` (tools/sessions/headless_end.py:43) refuses on every ignored file that it does not know, and its list had no entry for the Godot project. The engine and `get_art.py` write such files in every viewer worktree.

## Approach
Name the four kinds in the existing list. All of them are made again: by the next import of the project, or by `get_art.py` from the pinned release. The list is also read by the clean-up of merged worktrees, so it gets the same repair.

## Revert Path
Revert the commit.

## Implementation Notes
The test uses the real `viewer/.gitignore`. `viewer/reports/` stays off the list: the worker's own Godot script writes its reports elsewhere, so a folder there was made by hand.

## Test Summary
`test_session_headless_end.py` and `test_prune_merged_worktrees.py`: 106 passed on u24. The new test fails without the repair.

## Files Changed
tools/sessions/headless_end.py, tests/tools/test_session_headless_end.py

## Completion Summary
A finished viewer worker's folder can be removed by its planner with the normal command.
