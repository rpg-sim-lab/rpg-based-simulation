---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WORKER-CHANGES-FILES-ONLY-WITH-EDIT-AND-WRITE
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-A-WORKER-CHANGES-FILES-ONLY-WITH-EDIT-AND-WRITE

## Title
The worker rules say to change files only with Edit and Write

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
Reported by lead-planner-u24 on 2026-12-26 from the first RPG run of the worker trial.

## Scope
Two lines in the worker rules (edits, and one plain command per call), and the pack test that checks them.

## Out of Scope
Permission changes.

## Acceptance Criteria
1. Every start pack tells the worker to change files only with Edit and Write (test).
2. Every start pack tells the worker to give one plain command per call, searches included (test).

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/headless_worker.py

## Assumptions / Open Questions
Whether the length of the script caused the refusal was not tested.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Run r20261226133111-2bd9e7 put all its edits into one inline Python script of 16,078 characters. No allow rule matched, so it was refused and the run ended blocked after 3 minutes and 0.85 USD. A shorter script in run r20261226133023-63aa81 was allowed. The rules (tools/sessions/headless_worker.py:34) did not mention it.

Ubuntu run r20261226134135-f18c5f also ended blocked (97 s, 0.69 USD) on a compound search with grep, an awk loop and output to a file, as rpg-planner-ubuntu reported; its record was not read here. The rules asked for single commands only for checks.

## Approach
Say it in the common worker rules, so each planner need not repeat it.

## Revert Path
Revert the commit.

## Implementation Notes
Edited by the planner by hand. The second line was added after the close, before the first push; it replaces the line on running each check alone.

## Test Summary
Light script: `test_session_headless_runs.py` and `test_session_headless_worker.py`: 95 passed, also after the second line. ruff: no new finding in `headless_worker.py`.

## Files Changed
- `tools/sessions/headless_worker.py`
- `tests/tools/test_session_headless_runs.py`

## Completion Summary
Start packs carry the rule.
