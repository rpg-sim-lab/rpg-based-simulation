---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-WORKER-CHECK-KIT-CHECKS-TYPES-IN-TOOLS-AND-SHOWS-ONLY-NEW-ERRORS
artifact_type: test_plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Test plan

- Worker: `tests/tools/test_worker_check_kit.py`, `tests/tools/test_host_queue_classify.py`, `tests/tools/test_host_queue_approve.py` and `tests/tools/test_host_queue_vendored.py` with the light script; ruff check on the changed test file, no new finding.
- Planner, before the PR: the branch's kit as a live queue job on two tools files and two src files.
