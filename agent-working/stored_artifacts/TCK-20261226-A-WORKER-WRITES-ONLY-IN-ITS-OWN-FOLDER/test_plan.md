---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WORKER-WRITES-ONLY-IN-ITS-OWN-FOLDER
artifact_type: test_plan
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# Test plan
All under tests/tools, with the light script, one call each.
- New `test_session_headless_sandbox.py`: AC1 with real bubblewrap in a tmp repository and a second worktree; the order of the mounts; a missing path is skipped. Skip with a clear reason only where bubblewrap is not installed (CI); the pure argv tests always run.
- `test_session_headless_worker.py`: AC2 (use the existing hang and ignore-term modes), AC3, AC4. On CI without bubblewrap the fake-claude tests need a pass-through: monkeypatch in the test fixture only.
- `test_session_headless_runs.py`, `_end.py`, `_prune.py`, `test_session_roster.py`, `test_agent_working_paths_guard.py`: rerun.
