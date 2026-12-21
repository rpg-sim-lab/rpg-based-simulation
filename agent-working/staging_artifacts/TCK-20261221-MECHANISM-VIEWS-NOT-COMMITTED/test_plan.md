---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: test_plan
tags: [process-improvement]
---

# Test Plan

Stage A: tests/unit/tools/test_mechanism_views_build.py (5 views build into tmp_path with a structure marker and leave the committed copy byte-identical; real registry validates; broken registry fails validate) and test_mechanism_priority_derivation.py (make -n, generator into tmp_path, tamper -> STALE). Host run through the queue.
Stage B: the equality tests are replaced; a negative control that a broken registry fails.
Written at close of stage A.
