---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT
phase: open
date: 2026-12-20
tags: [ai, governance, delivery]
---

# Investigation: what runner v5 does today, and where "byte for byte" meets the scope

Evidence label: **inspected** (source read at `/mnt/data2/rpg-measure/lib/`, 12-20; nothing executed). Line numbers are the files as they are today. Shas (first 16): host_ask 6dba656963d584ff, host_approve 2a1368e435d0f067, host_wait 3f6b8851fab7a3c1, host_runner 0d99775b9c2a5620, busy_gate b1b1bafcc8ae9817, busy_gate_with_light_jobs 5312629af51caac1, rpg_light 9e89aea621e36ced, host_queue_common c47b0873e8075720, host_noop_kit d7fbc5dbcad5b466.

## What v5 does today (roles review M1b)
**Stale lock**
- Locks are `flock`s, released by the kernel when the holder dies, so a file is never "stale" by itself.
- Queue lock `host_queue.lock`: `hq_locked` waits 60 s, else rc 75 (`host_queue_common.sh:27-33`); `must_set` retries forever (`host_runner.sh:32`).
- Runner lock: a second runner waits 2 s then exits 2 (`host_runner.sh:22-23`).
- Job lock `host_job.lock` is inherited by the kit, so an orphan kit process keeps it: a new runner refuses to start (`host_runner.sh:25-26`); a running runner waits and notes it (`:97-99`).
- Reused pid: the kit is identified by pid + /proc start time (`host_queue_common.sh:55-67`).

**Runner crash**
- SIGTERM/INT/HUP: `on_signal` ends the job's session (TERM, KILL after 10 s) and marks it `stopped` (`host_runner.sh:42-48`).
- SIGKILL of the runner: no trap; the job stays `running`. Next runner's `reap_dead` marks a `running` job whose kit is gone as `ended rc=dead` (`:51-56`, `common:70-74`). `host_wait` does the same when no runner holds the lock (`host_wait.sh:19-30`); a live kit with no runner exits 4 (`host_wait.sh:27`).
- Kit killed or rc > 128: `ended`, rc `dead`, leftovers ended by session (`host_runner.sh:126-131`).

**Retry**
- None for jobs: `stopped` is final (`:129`, claim failures `:88`); the seat asks again. Only queue writes and the busy-gate wait retry (`:32`, `:112-115`).
- No job timeout and no MemoryMax in the runner (README "no job timeout").

**Aging / starvation**
- Strict file order: the first `approved` line wins (`:140`); a head-of-line job waits for the gate and blocks everything behind it (`:147`, sleep 60), no skipping.
- No expiry for `asked` or `approved` rows, no aging, no priority class. `host_wait --max-wait` (`host_wait.sh:8-35`, exit 3) is client-side only; it does not touch the row.

**Missing cases (all are C3 additions, not v5 behaviour):** job timeout and MemoryMax, approval expiry, class/approver on the ledger, prune. Per the dispatch, none is added to the byte copies.

## Conflicts between "byte-identical copies" (AC1) and the scope (for the planner)
1. **Queue root.** `host_queue_common.sh:2,6` set the queue root to the script's own directory, and `:3-5` exit 2 for any `HOST_QUEUE_DIR` outside `host_dry_runs/`. A copy inside the repo would use the repo as its queue; "queue root from env or flag" cannot hold without editing common.sh.
2. **Host path in a copy.** `host_queue_common.sh:8` hard-codes `HQ_REPO=/mnt/data/Working/rpg-based-simulation`; `rpg_light.sh:27` hard-codes `/mnt/data2/rpg-measure/busy-gate-light`. Byte-identical means these stay in the copies.
3. **Approver.** `host_approve.sh:8` hard-codes `SEAT = rpg-planner`; planner-path approval, approver from the binding and per_ticket refusal cannot be in it.
4. **Ledger shape.** 14 fixed columns, and claim refuses any other count (`host_runner.sh:78`); class, approver, standing-approval and prune fields cannot be added to the rows.
5. **Unlisted dependencies.** `host_queue_common.sh` is sourced by all four queue scripts and `host_noop_kit.sh` is the dry-run kit (`host_runner.sh:59`); neither is in the ticket's copy list.
6. **--max-wait already exists** in host_wait (exit 3); only the `waiting_host` mapping is new.

## Proposed layering (no edit to any copy)
- Repo is the source of truth for the copies under `tools/sessions/host_queue/v5/` (the 9 files above), with a sha256 table checked by a test and by `install`.
- `install` (Python) verifies the shas and copies the files into the queue root named by `registries/host_queue.yaml` (env var or flag, no host path in tracked code except inside the byte copies); the queue root keeps its own `host_runs/`, tsv and locks. This is how conflict 1 is met: the scripts already run from where their queue lives.
- New behaviour lives in a Python layer that writes through the same `host_queue.lock` flock and the same status/approved columns: planner-path approval (checks MemoryMax, timeout <= 60 min, no pending measure ask, per_ticket refusal, binding fail-closed), standing approval, class/approver/standing/prune rows in a sidecar `host_queue_ext.tsv`, and `--max-wait` to `waiting_host`. The runner still sees an ordinary `approved` row with the pinned sha.
- Cost of the layering: the planner path is enforced at approval time (static kit check), not by the runner.

## Ledger writers audit (rpg-planner condition, 12-20; per-file line numbers)
Every write to `host_queue.tsv` goes through `hq_locked` (flock on `host_queue.lock`, 60 s, `host_queue_common.sh:27-33`):
- `host_ask.sh:22-27`: `hq_init` and the append run inside `add`, called as `hq_locked add`.
- `host_approve.sh:22`: `hq_locked approve` (the `hq_set_unlocked` at `:20` is inside it).
- `host_runner.sh:99` claim: `hq_locked claim` (writes at `:88-89`); `must_set` (`:32`) and the signal handler (`:45`) call `hq_set` (= `hq_locked hq_set_unlocked`); `reap_dead` (`:54`) and `host_wait.sh:24` use `hq_locked hq_mark_dead_unlocked`.
- No other write to the TSV exists. Readers (`hq_line`, runner `:53`, `:140`) take no lock and rely on the temp-file + `mv -f` rewrite (`common:46-49`). The runner also writes `host_runs/<id>/pid` and `console.log`, which are not the ledger.
Result: no v5 writer bypasses the lock.

## Open gaps v5 keeps (for the planner to take to the lead, roles review M1b)
No runner-level timeout or MemoryMax; no approval expiry; no aging or head-of-line skipping; no retry of a stopped job; a runaway job holds the head of line.
