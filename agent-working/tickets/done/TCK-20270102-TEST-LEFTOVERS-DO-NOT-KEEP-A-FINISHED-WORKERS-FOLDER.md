---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-TEST-LEFTOVERS-DO-NOT-KEEP-A-FINISHED-WORKERS-FOLDER
phase: done
date: 2027-01-02
tags: [ai, observability]
---

# TCK-20270102-TEST-LEFTOVERS-DO-NOT-KEEP-A-FINISHED-WORKERS-FOLDER

## Title
Test leftovers do not keep a finished worker's folder

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
From rpg-planner-ubuntu, 2027-01-02: three merged, clean worker worktrees on ubuntu could not be removed, only because of files our own tests
had written. Every worktree that runs the wide tests ends like this.

## Scope
What `headless_cli end` and the removal of merged worktrees know as test output.

## Out of Scope
Changing some thirty test files to write elsewhere. Runs that someone named, or that a text cites: they still keep the folder.

## Acceptance Criteria
1. The reported leftovers go with the worktree: nine fixed names that only tests write, and the log of the websocket test's server.
2. A run with the made-up name `<world>_<seed>_<ticks>_<pid>_<hash>` goes under the two rules that hold for `run_…`: newer than the worker's first run, and cited nowhere.
3. A similar name that someone chose still refuses.

## Related Tickets
TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/headless_end_output.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/headless_end_output.py:20` lists what tests leave, and the list lacked these names. `tools/calibrate_simq.py:290` makes up a run name
that the patterns at line 33 did not know.

## Approach
Complete the list instead of changing the tests: it also frees the folders that exist already, and a run name made by a tool is judged as strictly as
the engine's own.

## Revert Path
Revert the commit; the folders are then refused again and stay.

## Implementation Notes
- This removes more than before: an uncited run of the scoring tools in a finished worker's folder goes with it, also when the worker started it by
  hand. The engine's own runs were treated so already. A run that matters is cited in the ticket, the PR or the worker's report, and then it refuses.
- The fixed names come from `tests/simulation_quality`, `tests/unit/engine`, `tests/arena` and `tests/observability`.

## Test Summary
End check and worktree removal tests: 116 passed. Not tried: the three folders on ubuntu; their planner runs `end` again after the merge.

## Files Changed
tools/sessions/headless_end_output.py, tests/tools/test_session_headless_end.py

## Completion Summary
A merged worker's folder can be removed after the wide tests ran in it.
