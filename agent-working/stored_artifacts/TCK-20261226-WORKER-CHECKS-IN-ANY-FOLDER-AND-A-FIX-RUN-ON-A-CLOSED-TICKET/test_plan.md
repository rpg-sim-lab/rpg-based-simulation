---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET
artifact_type: test_plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Test plan
Under tests/tools, with the light script.
- New `test_worker_check_kit.py`: each refusal; the VERDICT line and rc for one failing and all passing parts (stub `systemd-run` and the tools on PATH); the kit is accepted by the queue's kit rules (find the existing classify or kit test and reuse it).
- `test_session_headless_runs.py` and `_worker.py`: AC3 with a stub `gh`; AC4.
- Rerun `test_session_headless_*.py`, `test_host_queue_*.py`, `test_agent_working_paths_guard.py`, and tests found by searching the changed names.
- Planner: one real kit job with a test folder outside tests/tools, and one real worker run.
