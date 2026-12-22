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

# Investigation: host queue v6 (lane, cancel, caps, stale asks, no host path)

## Facts read (v5 as vendored, 588b845a1)
- `v5/host_runner.sh` runs one approved job at a time, oldest first (first `approved` row in file order). The job runs as `setsid -w env ... bash kit.sh` in the background; the runner does a bare `wait "$child"`, so nothing polls the ledger during a job and nothing enforces a time or memory cap. `end_session` (pkill -TERM -s, 10 s, pkill -KILL -s) is used only on a signal or an rc > 128.
- Ledger rows are 14 tab columns (`ledger.py`, `host_queue_common.sh` HQ_HEADER). Python writes only columns 7, 10, 12 (`set_columns_unlocked` allow-list); bash writes any column through `hq_set`. Statuses today: asked, approved, running, ended, stopped.
- Extra per-job facts live in sidecars, never in the 14 columns: `host_queue_ext.tsv` (schema=1, strict header: a different header reads as "no rows", which means measure, fail closed), `host_queue_audit.tsv`, `host_queue_standing.tsv`.
- `control.withdraw` is allowed to the asker, the asker's domain planner and rpg-planner, only on `asked` or `approved`, and writes one audit row first. `host_approve.sh` (rpg-planner, bash) sets status and column 12 only.
- `approve.measure_active` counts every `asked`, `approved` or `running` row that is, or may be, measure; `asked` rows of rpg seats count, so 26 stale rows from 12-14 blocked every plain job (q223).
- `host_queue_common.sh` hardcodes `HQ_REPO=/mnt/data/Working/rpg-based-simulation`; `registries/host_queue.yaml` says no host path lives there.
- v5 `rpg_light.sh` is mode 100644 in git (the other four scripts are 755); a kit calling it directly got rc 126 (q223). Git ls-files shows 5 files 644 and 5 files 755 in v5/.
- `install.py` verifies `SHA256SUMS` against `REQUIRED`, and the ledger header against `ledger.py`; `V5_DIR` is fixed.

## Host check (12-22)
`systemd-run --user --scope -p MemoryMax=<n>` works for this user (tested, ok). `timeout --kill-after` is coreutils. A cgroup OOM kill shows to the shell as rc 137 (SIGKILL) with no timeout involved; a timeout shows as rc 124 (rc 137 if the TERM was ignored and --kill-after fired).

## Design findings
1. **Cap storage.** Do not change the ext header (schema bump would make every existing ext file read as "no rows", so approved plain jobs turn into measure). Put the cap in a new sidecar `host_queue_caps.tsv` (schema=1: id, minutes, memory_mb, lane, set_by, set_at), written under the ledger lock in the same hold as the approve. The runner (bash) reads it with awk by id; a missing row means no cap, which means refuse.
2. **Status words.** New terminal statuses `cancelled`, `timed_out`, `oom_killed` (written by the runner, any column); one transient `cancel_requested` (written by the cli through `set_columns_unlocked`, col 7 only). `host_wait.sh` v6 treats the three new ones like `stopped` (exit 1). v5 readers never see v6 words because v5 is replaced at the cut at an empty queue; v6 reads all v5 rows unchanged (same 14 columns, same words).
3. **Cancel path.** The cli cannot kill a process it does not own safely; the runner owns the session. So cancel = ledger request + runner action: the cli writes the audit row and sets `cancel_requested` (running job) or `stopped` (asked/approved, i.e. withdraw behaviour); the runner polls the row every 2 s while the job runs, ends the session with the existing `end_session`, writes `cancelled` with who/reason/time in column 10 (the audit row holds the full record).
4. **Lane order.** Lane is derived from the cap at approval (minutes <= `short_lane_max_minutes` = 15, from host_queue.yaml) and stored in the caps row. The runner picks the oldest approved short row unless 2 shorts started in a row while a long one waits. The counter lives in the runner process; a restart resets it to 0, which only favors the long job. Documented.
5. **Cap enforcement.** Runner wraps the kit: `systemd-run --user --scope --quiet --collect -p MemoryMax=<n>M -p MemorySwapMax=0 -- timeout --kill-after=10 <m>m bash kit.sh`, inside the existing `setsid -w env` so session kill and the job lock behave as in v5. Classification after exit: cancel flag set -> cancelled; rc 124 or (rc 137 and elapsed >= cap) -> timed_out; rc 137 with elapsed < cap and no cancel -> oom_killed. This is a heuristic (a kit that kills itself with -9 reads as oom_killed); the status text says "rc 137, below the time cap".
6. **Stale asks (f).** `measure_active` ignores an `asked` row older than `stale_ask_hours` (host_queue.yaml, default set with rpg-planner; proposal 24). Expiry is written, not just skipped: status `stopped` with last = "expired: asked more than N h ago", plus an audit row. Done lazily inside `approve`'s lock hold, so no new daemon. Approved and running rows always count.
7. **No host path (g).** v6 `host_queue_common.sh` reads `HOST_QUEUE_REPO` and dies when unset (hq_die). Install writes nothing host-specific; the runner is launched with the var in its environment. v6 scripts are mode 755 in git; the vendored-table test checks mode bits and greps v6 for `/mnt/` and `/home/`.
8. **Gate (d).** v6 runner sources `busy_gate_with_light_jobs.sh` (v5 copy, same bytes, new SHA table entry in v6/, no edit) in place of `busy_gate.sh`.
9. **Install/revert.** `install.py` gets a directory argument (default stays v5; v6 dir selectable). Live cut: `.pre-c3b` copies of every live file, verify against live lib, record UTC time.

## Open for rpg-planner
- stale_ask_hours value (24 proposed). - Per-class default caps are NOT provided: cap required at rpg-planner approval, planner path gets 60 min / 2G from config. - The oom heuristic in item 5.
