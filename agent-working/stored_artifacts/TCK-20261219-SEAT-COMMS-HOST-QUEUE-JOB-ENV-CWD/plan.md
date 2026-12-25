---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD
tags: [process-improvement]
---

# Plan: a clean environment and a set folder for each host job

rpg-planner reviewed this design on 2026-12-25 and said yes. The live queue is not touched by this work: the install is a later step on rpg-planner's yes.

## Files

1. `tools/sessions/host_queue/v6/host_runner.sh`, function `run_job`, only the part that starts the job.
   - **Environment.** The job starts with `env -i` plus these names, each only if the runner has it set: `HOME PATH LANG USER LOGNAME XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS UV_CACHE_DIR RPG_MEASURE_CACHE`. Then `HEAD_WANT` and the asked `*_WANT` values, as today. `env -i` stands before `systemd-run`, which needs the two bus names. The loop that unsets `*_WANT` and the `unset PYTHONPATH ...` line are then not needed: remove them.
   - The list of names is one array near the top of the script, with a comment that says why each group is there.
   - **Folder.** The kit starts in the folder named by the asked `TREE_WANT` value, else in its own run folder `host_runs/<id>`. `TREE_WANT` must be an absolute path to an existing folder. If not, the row ends `stopped` with a summary that names the folder, and the kit never starts. Do this check next to the kit sha check, with the same clean-up (release the job lock, clear `current`).
   - `TREE_WANT` is also passed to the kit like every other `*_WANT` value.
   - **Record.** Write the start folder and the passed names (never values) to `host_runs/<id>/job_env`. Do NOT print them to `console.log`: the runner treats an empty console as "the kit printed nothing" and takes the last console line as the summary.
2. `tools/sessions/host_queue/v6/SHA256SUMS`: the new sha of `host_runner.sh`. Only this line changes. This is the repo's own table for a changed v6 script, as in PR #1263.
3. `docs/guides/host_queue.md`: one short section, "What a job inherits": the names, the folder rule, `TREE_WANT`, the `job_env` record, and that a kit needing another name sets it itself or asks rpg-planner to add it to the list.
4. `tests/tools/test_host_queue_job_env.py`: see test_plan.md.

`v5/` is the unedited rollback copy: no change. No new ledger column, no change to `host_ask.sh`, `classify.py` or `host_queue.yaml`.

## Scope guards

- Lock file descriptors, `setsid`, the memory scope, the wrapper that traps TERM, cancel, timeout and OOM handling stay as they are.
- The runner's own environment stays as it is; only the job's changes.
- No run against `/mnt/data2/rpg-measure/lib`, no `cli install`, no `host_ask.sh` on the live queue.

## After the build (the planner does it)

A dry run on a scratch queue root holding the changed scripts, as one job on the live queue approved by rpg-planner: the real kit `newborn_kit_v1.sh` with the arguments of its earlier run q621 and a new output folder, output compared with q621's; and one plain pytest job with `TREE_WANT`. Then rpg-planner's review, then the install.

## Acceptance criteria

| AC | covered by |
|---|---|
| 1 | the planner's dry run above |
| 2 | rpg-planner's review, cited in the ticket |

## Durable state, lifecycle and clocks

`job_env`: one small file per run in the job's run folder; deleted with it by the existing prune.
