---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS

## Title
The worker check kit type-checks tools files and shows only new errors

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R2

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
5. A missing mypy, which ends with rc 1 and no error line, does not give `mypy=0` and is not filtered (test).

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
- The kit's mypy part runs with `--explicit-package-bases --no-error-summary`. On mypy rc 0 or 1 a second sandboxed step runs `codebase.gates.mypy_gate --mypy-output` and its code becomes `mypy=`; any other code is kept and the tail of `mypy.log` is printed.
- One change to the plan: the filter step also binds `mypy.log` read-only, because a job folder under `/tmp` (the tests) is hidden by the private `/tmp`.
- `python3 -m` ends with rc 1 when a module is missing, the same code as found errors. When mypy ends with 1 and `mypy.log` has no `: error:` line, the kit sets `mypy=2`, does not filter and prints the tail of `mypy.log`.
- mypy shows errors only in the named files: the tree is on `PYTHONPATH`, so mypy treats imported modules as installed packages and hides their errors (q877 read `src/core/state.py`, which has 35 baseline rows, and printed none). Kept, and stated in the guide: a worker names the files it changed, and CI's gate checks all of `src/`.

## Test Summary
- Old kit, new tests: 3 failed ("Source file found twice under different module names", mypy rc 2), 31 passed. The fourth new test (mypy cannot check) already passed there.
- New kit, `test_worker_check_kit.py`, `test_host_queue_classify.py`, `test_host_queue_approve.py`, `test_host_queue_vendored.py`: 191 passed, 1 skipped.
- Missing-mypy test (a committed stand-in `mypy.py` that ends like a missing module): red before the guard (`mypy=0`), green after.
- ruff on the test file: 31 findings, all on functions that were there before; none on the new ones.
- Live queue job q877 at 444bf6798, two `tools/` and two game files: `mypy=0` in 10 s. Both logs were empty, so its cache was read: mypy had checked all four files under their full module names. None of the four has a baseline error.
- Live queue job q880, `src/core/state.py` and `src/core/dirty.py`: 41 errors in `mypy.log`, none new, `mypy=0` in 8 s.
- Planner's rerun at the closing head, the four files above plus the two headless worker files and the paths guard: 297 passed, 1 skipped.

## Files Changed
- `tools/sessions/host_queue/worker_check_kit.sh`
- `tests/tools/test_worker_check_kit.py`
- `docs/guides/host_queue.md`
- this ticket and its `stored_artifacts` plan and test plan

## Completion Summary
The kit type-checks `tools/` files and reports only errors that are not in main's baseline; proven by tests and two live queue jobs. After the merge the planner reinstalls the kit beside the queue scripts.
