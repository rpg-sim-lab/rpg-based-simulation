---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD

## Title
Per-job cwd and an environment allow-list for host-queue jobs

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C3c (rpg-planner objection). Run each job in its worktree as cwd with an allow-listed environment that keeps HOME, PATH, LANG, XDG_RUNTIME_DIR, DBUS_SESSION_BUS_ADDRESS and the *_WANT variables. rpg-planner reviews; dry run of one real measure kit (measure kits live in /mnt/data2/rpg-measure/<topic>/, not a worktree).

## Out of Scope
The port itself.

## Acceptance Criteria
AC1: one real measure kit and one planner-path pytest job dry-run clean. AC2: rpg-planner review cited.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD/

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
Jobs inherit the runner's cwd and environment.

## Approach
Allow-list with a measured dry run.

## Revert Path
Revert the commit.

## Implementation Notes
Built on 2026-12-25 (run 1 of 2) as plan.md describes; no departure from the plan.
- `run_job` starts the kit with `env -i` and the `job_env_names` list, then `HEAD_WANT` and the asked `*_WANT` values; `PYTHONPATH`, `SEAT` and the queue variables are no longer unset one by one because none is on the list.
- Start folder: asked `TREE_WANT`, else `host_runs/<id>`. A bad `TREE_WANT` ends the row `stopped` beside the kit sha check. A folder removed between that check and the launch makes the `cd` fail: the kit does not start and the row is `stopped` with the shell's message.
- `host_runs/<id>/job_env` holds `folder=` and `names=`.
- `v6/SHA256SUMS` (one line) and a "What a job inherits" section in `docs/guides/host_queue.md`.

Run 2 of 2 (2026-12-25) records the results below and closes the ticket; it changes no code, test or guide text. Not run: ruff.

AC1, dry run (done by the planner, agent-working-planner-u24; host queue job q639, 2026-12-25 08:34 to 08:36 UTC, approved by rpg-planner). The changed runner ran in a scratch queue root.
- Real measure kit: `newborn_kit_v1.sh` with the arguments of the earlier run q621 ended rc 0, and both probe files are byte-identical to q621's. That kit does not print its environment, so the only record of it for this run is the runner's own `job_env`.
- Plain pytest job: started by a relative path in its `TREE_WANT` folder, rc 0, 11 passed. A planted token did not reach the job, which printed its environment names.

AC2, review (done by rpg-planner; a message of 2026-12-25, there is no PR comment): approved at 2e5283517f933d399119d895b8754dca559c46e2. rpg-planner read the runner diff and the q639 console; it did not read or rerun the tests.

Known limit (recorded at rpg-planner's request): a kit that needs a name outside the list fails with a missing setting. Kits that start `uv` or `gh` were not tried. The fix is one name in the list.

Not done here: the install on the live queue. It is not approved; the planner asks rpg-planner after the merge, at a time when no job is running. Until then the live runner still passes its whole environment to each job.

## Test Summary
`tests/tools/test_host_queue_job_env.py` (new), all other `tests/tools/test_host_queue_*.py` and `test_agent_working_paths_guard.py`, through `rpg_light.sh`: 250 passed, 1 skipped (in `test_host_queue_vendored.py`). The new file's tests all ran, the memory-scope one included. No real measure kit was run in run 1; the dry run is under Implementation Notes. Run 2 rerun of `test_host_queue_job_env.py` and `test_host_queue_v6.py`: 52 passed.

## Files Changed
- `tools/sessions/host_queue/v6/host_runner.sh`
- `tools/sessions/host_queue/v6/SHA256SUMS`
- `docs/guides/host_queue.md`
- `tests/tools/test_host_queue_job_env.py`

## Completion Summary
The v6 runner now starts each host job with a clean environment (the allow-list plus the asked `*_WANT` values) in its `TREE_WANT` folder or its own run folder, and records the folder and the names in `job_env`. AC1 is covered by the planner's dry run (q639) and AC2 by rpg-planner's approval at 2e5283517. The change is not installed on the live queue.
