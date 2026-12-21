---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT
phase: open
date: 2026-12-22
tags: [ai, governance, delivery]
---

# Plan: host queue v6 (short lane, cancel, caps, stale asks, no host path)

Written before code; architecture-reviewer design-fit pass and rpg-planner BLOCKING review come next. A shared mechanism (the queue every seat uses), so design-fit applies. Facts and choices: investigation.md.

## Design (what and why)
- Vendored `tools/sessions/host_queue/v6/`, v5 untouched. v6 files: the v5 nine, each copied then changed only where listed, plus `SHA256SUMS`, all mode 755. `busy_gate.sh` and `busy_gate_with_light_jobs.sh` copied unchanged.
- **host_queue_common.sh**: `HQ_REPO` from `HOST_QUEUE_REPO`, die when unset. Add `hq_cap` (awk read of caps sidecar) and `hq_is_new_status`.
- **host_runner.sh**: pick order (lane + aging), refuse a job with no caps row (status `stopped`, "no cap declared"), wrap with systemd-run + timeout, poll loop (2 s) for cancel request, classify result into ended/stopped/cancelled/timed_out/oom_killed.
- **host_approve.sh**: rpg-planner path takes `--cap-minutes N --cap-mem-mb M` (required, refuse otherwise) and writes the caps row under the same lock.
- **host_wait.sh**: new terminal statuses exit 1.
- **Python**: `ledger.py` new status constants, `CANCEL_REQUESTED`; `ext.py` caps table (own file, schema=1); `approve.py` caps on both paths (planner path = config 60 min / 2G), stale-ask expiry in `measure_active`'s caller; `control.py` `cancel()`; `cli.py` `cancel` and `--cap-minutes/--cap-mem-mb` on approve; `config.py` + `host_queue.yaml` new keys (`short_lane_max_minutes`, `stale_ask_hours`, `aging_after_shorts`); `install.py` takes the version dir, `REQUIRED` per version.
- No change to the ext table header; the ledger keeps 14 columns, so v5 rows read unchanged.

## Data ownership and lifecycle (design-fit questions)
- Caps row: written once at approval under the ledger lock, never edited, read by runner and tests; pruned with the job's ext row by `prune.py` (add to its plan). Statuses are typed words defined in `ledger.py`, the audit table keeps who/why/when for cancel and expiry.
- One use case coupling check: the lane threshold and aging count are config, the runner and tests read the same yaml values (the runner reads them from an env file written by install, not from the repo, so no host path/yaml parse in bash).

## Order of work
1. v6 dir + SHA256SUMS + install/verify for v6 (AC5, AC5c). 2. caps sidecar + approve/cli (AC3 approval side). 3. runner: lane, caps, cancel, statuses (AC1-3). 4. control.cancel + cli (AC2). 5. stale-ask expiry (AC5b). 6. tests (test_plan.md) via queue. 7. docs: delivery_process.md host queue rule, README for v6. 8. gate-v5-light dry run (AC4). 9. install at an empty queue with rpg-planner (AC6).

## Scope guards
No edit to v5; no CLAUDE.md or settings; no C3c cwd/env; `prune --apply` untouched; live root not touched until step 9.

## Risks
Bash runner polling alongside `wait` (use `wait -n` with a 2 s sleep tick, keep lockfd closed in children as v5 does); oom heuristic; seconds-scale test unit must not leak into live (test-only env, refused when the live root is set).

## Design-fit review changes (architecture-reviewer, verdict CHANGES, all taken)
Supersedes the matching lines above.
- **Cancel keeps status `running`.** No `cancel_requested` status. `cli cancel` takes the ledger lock and, only if the row is still `running`, writes `host_runs/<id>/cancel` (who, reason, UTC time) and one audit row. A job that already ended is refused ("already ended"): a natural finish beats a late cancel. The runner polls for the file every 2 s, and also checks it once before launching the child (claim, quiet-minute and gate waits), then ends the session and writes `cancelled` under the lock, re-reading the row first. Because the row stays `running`, `measure_active` keeps counting it through the kill grace.
- **`end_session` runs after every non-zero classification** (cancel, timed_out, oom_killed, rc > 128), not only rc > 128, so no process keeps `host_job.lock`.
- **OOM is a fact.** Inside the scope, after `timeout`, the wrapper reads `oom_kill` from the scope's `memory.events` (via `/proc/self/cgroup`) and writes it to `host_runs/<id>/oom`. `oom_killed` = that count > 0; `timed_out` = rc 124, or rc 137 with the timeout's kill-after fired (the wrapper writes `host_runs/<id>/timeout` when `timeout` returns 124/137). No elapsed-time heuristic.
- **Caps.** Written before status flips to `approved`, in the same lock hold. The standing-approval path takes the planner-path cap from config (60 min / 2G); a standing grant never carries a bigger cap. The bash reader checks the `#schema=1` line as ext.py does. The caps row is retained, and `prune.py` is extended to cover it in this PR (a test).
- **Stale-ask expiry** is an explicit `expire_stale_unlocked` called at the top of `approve`'s lock hold; `measure_active` stays read-only. New typed terminal status `expired` (not text in column 10); the audit row records it; `host_wait.sh` v6 treats `cancelled`, `timed_out`, `oom_killed`, `expired` as terminal (exit 1).
- **Revert.** v5 `host_wait.sh` knows only ended/stopped. The revert step at an empty queue is `cli revert-statuses`, which rewrites the four v6 words to `stopped` with column 10 keeping the original word and text, one audit row per row; documented in the ticket's revert path and tested.
- **Env file.** Install writes `host_queue_v6.env` (lane threshold, aging count) from host_queue.yaml; `cli verify` compares it with the yaml.
- **`move_before` and lanes.** `move_before` reorders file order inside a lane; the lane pick and aging rule come first. A moved long job still waits for the aging turn. Documented, tested once.
