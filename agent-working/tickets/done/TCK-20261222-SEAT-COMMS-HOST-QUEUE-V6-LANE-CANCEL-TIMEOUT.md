---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT
phase: done
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT

## Title
C3b: host queue v6, with a short-job lane, cancel of a running job, a runner-enforced timeout and MemoryMax, and the v5-light gate

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 14; src 0; layers 1

## Request Summary
This is C3b of TCK-20261219-SEAT-COMMUNICATION-EPIC, decided by the owner on #1093 7921008571, item 4. It comes next after the C3 go-live and before lazy conftest, C2 and C1. The owner accepted three gaps for go-live: no cancel, no priority, and no runner timeout. This ticket closes them.

Scope a-d was approved by lead-planner-u24 on 2026-12-22, with its calls on the three open questions. rpg-planner may object at review, and an objection goes to the owner via the lead.

## Scope
The vendored v5 is never edited. This ships as a new vendored v6 under `tools/sessions/host_queue/v6/`, with its own SHA256SUMS. Bump `ledger.py`'s version and columns only if the row shape changes, and if it does, read v5 rows on the old shape.

a. **Short lane.** A job whose approved cap is 15 minutes or less goes in a short lane, and starts ahead of waiting long jobs. Aging: after 2 short jobs start in a row while a long job waits, the long job starts next, so no long job starves.

b. **Cancel a running job.** Add `cli cancel <qNN> --reason "<text>"`. It is allowed for the same set that may withdraw: the job's approving planner, rpg-planner, and the asking seat for its own job.
   - The runner kills the job's whole process group: TERM, then KILL after a grace period.
   - The ledger records `cancelled`, with who cancelled, the reason and the time. Every cancel is audited.
   - A cancel on a job that is waiting, not running, behaves like withdraw.

c. **Runner timeout and MemoryMax.** Each job has a declared cap (minutes and memory). The runner runs it under `timeout --kill-after` and `systemd-run --scope -p MemoryMax=`, and the ledger records `timed_out` or `oom_killed`.
   - Planner-path jobs keep the 60 min / 2G cap.
   - At rpg-planner approval the cap is a REQUIRED field, with no silent default. rpg-planner sets the size: measure, sim and behaviour kits run long (q210 took 142 min, and q213 ran 4.5 h or more).
   - The runner refuses to start a job with no cap.

d. **Fold in TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT.** The v6 runner sources `busy_gate_with_light_jobs.sh` in place of busy_gate.sh v4. That ticket closes in this PR too, on its own AC1, a dry run of one measure kit with one light job beside it.

f. **Stale asks.** Found live on 2026-12-21. `approve` refuses every plain job with measure-active while any measure row is asked, approved or running. 26 RPG rows sat in `asked` from 12-14 and were never withdrawn, so no planner-path job could run (q223). In v6, an `asked` row older than a set age (in host_queue.yaml, value set with rpg-planner) no longer counts as measure-active. It is marked `expired` in the ledger, with a log line, and its seat can re-ask. Approved and running rows always count.
g. **No host path in code.** Two items, both from the go-live (12-22).
   - v5 `host_queue_common.sh` hardcodes `HQ_REPO=/mnt/data/Working/rpg-based-simulation`, while `registries/host_queue.yaml` says no host path lives there. In v6, read the repo path from an env var (e.g. `HOST_QUEUE_REPO`), set by install or by the runner's environment. Refuse with a clear message when it is unset; never fall back to a hardcoded path. The ubuntu lead found this on 12-22, relayed by lead-planner-u24.
   - The vendored `rpg_light.sh` is mode 100644, so a kit that calls it directly fails with rc 126 (q223). Ship v6 scripts with the exec bit set in git, and check it in the SHA-table test.
e. **Install.** Install at an empty queue with the runner idle, at a moment agreed with rpg-planner, as for C3. Keep a `.pre-c3b` copy of the live files for revert, run `verify` against the live lib, and record the cut time in UTC in the epic.

Tests: a fake runner on a scratch root, in tests/tools, covering:
- lane order, and the aging rule after 2 shorts;
- cancel by each allowed role, refusal for any other role, and cancel on a waiting job;
- timeout kill and MemoryMax kill;
- refusal of a job with no cap;
- reading v5 ledger rows;
- the SHA table check for v6.

Run them through the queue or `rpg_light.sh`.

## Out of Scope
- C3c (per-job cwd and env allow-list).
- Approval expiry beyond today's standing 24 h.
- Any edit to v5 files.
- `prune --apply`.
- CLAUDE.md and settings.

## Acceptance Criteria
- [x] AC1: Lane order and the aging rule are proven by tests. A long job starts after at most 2 shorts.
- [x] AC2: `cancel` kills a running job's process group and records `cancelled`, with who, why and when. A role outside the allowed set is refused, with a test for each role.
- [x] AC3: The runner enforces each job's cap (timeout and MemoryMax) and records `timed_out` or `oom_killed`. A job with no declared cap is refused. rpg-planner approval requires a cap.
- [x] AC4: v6 sources busy_gate_with_light_jobs.sh. The GATE-V5-LIGHT AC1 dry run (one measure kit with one light job beside it) is in the Test Summary.
- [x] AC5: v5 ledger rows still read, and the v6 SHA table is verified.
- [x] AC5b: A test shows that a stale `asked` measure row past the set age expires and no longer blocks a plain job. Approved and running rows still block.
- [x] AC5c: No v6 file names a host path. The repo path comes from an env var, and the runner refuses when it is unset, with a test. Every v6 script is executable in git, and a test checks it.
- [x] AC6: The install is done at an empty queue, with the `.pre-c3b` copy, a live verify and the cut time recorded.
- [x] AC7: An rpg-planner BLOCKING review comment is cited before the PR, and an architecture-reviewer pass on plan.md is done before code (a shared mechanism).

## Related Tickets
- TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE (must be live first).
- TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT (#1184).
- TCK-20261219-SEAT-COMMS-HOST-QUEUE-GATE-V5-LIGHT (folded in, closes here).
- TCK-20261219-SEAT-COMMS-HOST-QUEUE-JOB-ENV-CWD (C3c).
- TCK-20261219-SEAT-COMMUNICATION-EPIC.

## Related Docs
- `docs/guides/delivery_process.md` (host queue rule, from the C3 go-live).
- `agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT/plan.md`.

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT/`.

## Related Code Areas
- `tools/sessions/host_queue/` (cli, approve, control, ledger, install, config; new `v6/`), `registries/host_queue.yaml`, `tests/tools/test_host_queue_*.py`.

## Assumptions / Open Questions
- The lead's calls (2026-12-22): the short-lane threshold is 15 min or less; cancel follows the withdraw set; there is no default cap, so the cap is required at rpg-planner approval. rpg-planner may object at review, and if it does, the question goes to the owner via lead.
- `systemd-run --user --scope` must be available to the runner's user. Check this on the host in investigation.md before relying on it.

## Durable state, lifecycle and clocks
N/A: no src change. The queue ledger is host state under the live root. The new statuses (`cancelled`, `timed_out`, `oom_killed`) and the cap field are typed ledger columns, defined in ledger.py with tests.

## Problem
Owner 7921008571 accepted three gaps for go-live: no cancel, no priority, and no runner-level timeout or MemoryMax. So short jobs wait behind multi-hour kits, and a runaway job holds the line.

## Approach
Vendor a v6 runner with a short lane plus aging, cancel by the withdraw set, enforced caps, and the v5-light gate. Swap it in at an empty queue.

## Revert Path
Copy the `.pre-c3b` live files back at an empty queue, then revert the PR.

## Implementation Notes
- Plan: staging_artifacts/<ticket>/plan.md; design-fit pass (architecture-reviewer, CHANGES, all taken) and rpg-planner's BLOCKING OK at plan commit 6f61c8ccf2e9ccd8423328cfe62091087084df27 (message to this seat, 2026-12-22; planner asks rpg-planner to repeat it on the PR) for AC7.
- Review fix H1 (rpg-planner, BLOCKING at df4ddfaa5): kits run work in the foreground, so a single TERM to the kit's `timeout` never reached the child. `timeout` is gone: the runner holds the deadline itself, writes `host_runs/<id>/timeout` when it fires, and on cancel and on timeout sends one TERM to every process of the job's session, waits `kill_grace_seconds`, then KILL. M1 (timed_out only from that marker), M3 (`OOMPolicy=continue`, wrapper traps TERM to write the oom count), L1-L5 and rpg-planner's follow-ups (i) (scratch refused on a root holding a ledger without the marker) and (ii) (poll overrun documented) are in. The request audit row is now `cancel-request`; the `cancelled` status is the record that the runner acted.
- Vendored v6 differs from v5 only where listed in plan.md; `busy_gate.sh` (v4) is not shipped, `busy_gate_with_light_jobs.sh` is byte-identical to v5's.

## Test Summary
New tests: tests/tools/test_host_queue_v6.py. Runs through the host queue (kit shape of v6a/b/c, planner-approved):
- q227 (head 43464195e): 1396 passed, 1 skipped, 3 failed (1400 total). All three were mine: two standing-claim tests (`standing.claim` did not pass its clock to `approve`, so fixture asks older than 24 h expired; code fix) and the OOM test (`bytearray(n)` touches no memory, so the cap was never hit; test fix: allocate real bytes).
- AC4 dry run (q230, rpg-planner-approved measure row, kit /mnt/data2/tmp-u24/awr/kits/ac4_measure_kit.sh sha c6cddd85; evidence /mnt/data2/tmp-u24/awr/ac4/{gate.final.log,light1.out,light2.out}): with the v6 `rpg_light.sh` and the light gate, a light pytest beside no heavy job read free (10 of 10 samples while it ran, `rpg_busy` rc 1); a fake measure (python `arm_child` + rpg-measure path) read busy (24 of 24 alone, 11 of 11 with a light job beside it); both light jobs passed (56 passed, 1 skipped). One phase-1 sample (00:31:53, the second after light job 1's pytest exited) read busy: a known one-second fail-closed blip in the teardown window, with the v5 gate byte-identical; rpg-planner accepted AC4 on reading gate.final.log (phase 1: 34 free + 1 busy; phase 2: 35 busy) and asked for no change.
- q228 (head 83c70ba93): 1398 passed, 1 skipped, 1 failed (1400 total). The failure was a real runner defect: on cancel the kit's EXIT trap did not finish, because the kit got several SIGTERMs (the session kill plus timeout's own forwarding) and a later one cut the trap short. Fix ceb8c25ad: one TERM to the kit's `timeout --foreground`, the grace, then end_session.

- Review fixes: q231 withdrawn after a test fix; q232 (head 4a708766f, planner-approved): 1404 passed, 1 skipped (live-lib compare; HOST_QUEUE_LIVE_LIB unset), 1405 collected = 1405 ran; the OOM test ran unskipped. rpg-planner's citable code-review OK at 4a708766f (2026-12-22) covers H1, M1-M3, L1-L5.
- q234 (head d4282631e, Rule A cards): 1404 passed, 1 skipped, same skip.
- q237 (head 958eecb39, follow-ups i and ii): test_host_queue_v6.py + test_host_queue_vendored.py, 46 passed, 1 skipped.
- AC6: v6 installed on the live root at 2026-12-22T02:02:45Z after the owner's typed approval (the classifier had refused the first attempt at 01:52:04Z; reported 01:54:07Z, approved 02:02:29Z); runner pid 469006; noop smoke q233 rc 0 at 02:10:08Z (rpg-planner: AC6 accepted). Revert: restore /mnt/data2/rpg-measure/lib/.pre-c3b, then `cli revert-statuses`.
- Known gap: (iii) no test runs a nested `systemd-run --user --scope` child in the foreground; the session TERM covers it by design.
- Known gap: the interim: main's cli is v5 and writes no caps row; planners approve from this branch's tree until the PR merges.
- CI on #1208 at 747d1e6b4 ran the 3 scope tests and they failed (`Tools · f–z`). Cause: `tests/tools/conftest.py` gives every tools test a tmp `XDG_RUNTIME_DIR`; the skip probe ran before that, so it passed, and the tests could not reach the user manager on a runner with no `DBUS_SESSION_BUS_ADDRESS` (u24 has it set, so q241 passed there). Fix: the 3 tests get the real `XDG_RUNTIME_DIR` back, and the probe now requires a nested scope that is listed and a `MemoryMax` that kills. Reproduced on u24 with `env -u DBUS_SESSION_BUS_ADDRESS`. CI at 3d64de2c3 ran them (below).
- q255 (head 0d91db903, planner-approved, on u24): rc 0; the 3 scope tests ran and passed with `DBUS_SESSION_BUS_ADDRESS` unset, as on CI (`3 passed, 38 deselected`); v6 + vendored files 46 passed, 1 skipped (the live-lib compare, `HOST_QUEUE_LIVE_LIB` unset; no scope test skipped).
- Merged head 106929b38 (main 0c9347c21, no conflict), light run of the six `test_host_queue*.py` files on u24: 148 passed, 1 skipped (the same live-lib compare).
- CI on #1208 at 3d64de2c3: the 3 scope tests ran and passed on the GitHub runner (junit artifact of the f–z job, read by agent-working-planner-u24: oom_killed 0.369 s, cancel 1.390 s, timeout 5.089 s).
- This branch's 2026-W52 rows in `context_over`, `governing_edits`, `manual_actions` and `reset_boundary` were moved to the per-branch files of #1219, so the PR no longer touches the four shared files.

## Files Changed
tools/sessions/host_queue/v6/ (new, SHA256SUMS), tools/sessions/host_queue/{approve,cli,control,install}.py, tests/tools/test_host_queue_v6.py, docs/guides/host_queue.md, agent-working monitoring data.

## Completion Summary
Host queue v6 (short/long lanes with aging, per-job time and memory caps, cancel, timeout by runner deadline, session-wide TERM then KILL) is vendored, tested through the queue, and live on u24 since 2026-12-22T02:02:45Z.
