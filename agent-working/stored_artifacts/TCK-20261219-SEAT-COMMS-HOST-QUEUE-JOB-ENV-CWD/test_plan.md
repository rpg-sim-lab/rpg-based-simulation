---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD
tags: [process-improvement]
---

# Test plan

New file `tests/tools/test_host_queue_job_env.py`, using the helpers in `host_queue_support.py` (scratch root, `--drain` runner). Give the runner planted variables through `start_runner(root, NAME=value)`.

## Proof Plan

1. A kit that prints `env` names: a planted `SECRET_TOKEN`, `SSH_AUTH_SOCK`, `CLAUDE_CODE_SESSION_ID`, `PYTHONPATH` and an un-asked `OTHER_WANT` do not reach it.
2. `HOME`, `PATH`, `XDG_RUNTIME_DIR` and planted `RPG_MEASURE_CACHE` reach it with their values; an allowed name the runner does not have is absent, not empty.
3. `HEAD_WANT` and an asked `X_WANT` reach it with their values.
4. Without `TREE_WANT`, `pwd` is the job's run folder.
5. With `TREE_WANT` set to an existing folder, `pwd` is that folder.
6. `TREE_WANT` that is missing, or relative: the row is `stopped`, the summary names the folder, and the kit did not run (it would have left a file). A second approved job still runs after it.
7. `job_env` holds the folder and the names, and no planted value.
8. A kit that prints nothing is still `stopped` with "rc 0 but the kit printed nothing".
9. One job with the memory scope on (`HQ_NO_SCOPE=0`) starts and ends rc 0, so `systemd-run` works with the short environment. Use the same skip rule as the scope tests in `test_host_queue_v6.py`.

Then all `tests/tools/test_host_queue_*.py`, `tests/tools/test_agent_working_paths_guard.py`.

Not tested here: a real measure kit (the planner's dry run).
