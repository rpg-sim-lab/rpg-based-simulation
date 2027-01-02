---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-PLANNER-CAN-START-BACKGROUND-WORKERS
artifact_type: test_plan
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# Test plan

Written while the change was built, after the draft existed.

- Normal: a run with one test and with 120 tests ends with 0; a script that ends with 0 gives 0.
- Failure: a failed test, no test, a script error beside a good summary, a script error on the error stream, a failed import, a script error in the import.
- Limits: both engine calls get `-k 10`; the second limit is smaller than the first by the time that the import took; a script never gets more than 180 s.
- Refused, nothing run: wrong mode, paths outside the two folders, options, missing engine, screen or folder, a second run at the same time.
- Roles: grant only for the planner, one command of one role is refused to every other role, generated cards match.
- Real engine: viewer-planner on ubuntu, in the worker's sandbox settings.
