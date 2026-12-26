---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS
phase: open
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS

## Title
The worker check kit type-checks tools files and shows only new errors

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Found in the first live run of the kit (queue job q869): the mypy part ended with rc 2 and checked nothing. Agreed with lead-planner-u24 and rpg-planner on 2026-12-26: fix it in the next agent-working PR, and print only errors that are not in main's baseline.

## Scope
1. The mypy part gives files under `tools/` their right module names.
2. The mypy part's result counts only errors that are not in the committed baseline.
3. The host queue guide says so.

## Out of Scope
The other parts of the kit; a mypy form for ubuntu; the CI gate; the baseline itself.

## Acceptance Criteria
1. `MYPY_WANT` on a file of a package under a folder without `__init__.py`, imported by its full name, is checked (test).
2. A run whose only errors are in the baseline gives `mypy=0`; one new error gives `mypy=1` (test).
3. When mypy itself cannot check (rc other than 0 or 1), the verdict is not 0 (test).
4. The planner approval path still accepts the kit (existing test).

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Related Docs
docs/guides/host_queue.md (The worker check kit)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS/

## Related Code Areas
tools/sessions/host_queue/worker_check_kit.sh, codebase/gates/mypy_gate.py, tests/tools/test_worker_check_kit.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
mypy stops with "Source file found twice under different module names" for `tools/sessions/` (tools/sessions/host_queue/worker_check_kit.sh:92), because `tools/` has no `__init__.py`. On game files the kit also reports errors main already has, so it is red for errors the worker did not cause.

## Approach
Pass `--explicit-package-bases` to mypy, then filter its output with the CI gate's own baseline filter.

## Revert Path
Revert the commit and reinstall the earlier kit beside the queue scripts.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
