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

# Plan: host queue port (C3), layered, no copy edited

Governs: epic plan 19902700f section C3 and the planner's ruling of 12-20 (conditions 1-5). Evidence for v5 behaviour: investigation.md (inspected).

## Design in one paragraph
The 9 v5 files are vendored byte-identical in `tools/sessions/host_queue/v5/`; an `install` step verifies them and copies them to the queue root (from `registries/host_queue.yaml`: env `HOST_QUEUE_ROOT` or `--root`; no host path in new code). All new behaviour is a Python layer that writes only v5's own status/approved columns, in v5's exact line format, under v5's own `host_queue.lock` flock, and keeps everything else (class, approver, standing approval, prune) in a sidecar `host_queue_ext.tsv` that v5 never reads.

## Files (12)
| file | role |
|---|---|
| `tools/sessions/host_queue/v5/{host_ask,host_approve,host_wait,host_runner,busy_gate,busy_gate_with_light_jobs,rpg_light}.sh`, `host_queue_common.sh`, `host_noop_kit.sh` | the 9 vendored copies, never edited |
| `tools/sessions/host_queue/v5/SHA256SUMS`, `v5/README.md` | sha table (full 64-hex) and the exemption text: host paths exist only in the vendored copies (`host_queue_common.sh:8`, `rpg_light.sh:27`) |
| `tools/sessions/host_queue/{ledger,config,ext,approve,standing,prune,install,cli}.py` (+ `__init__.py`) | the Python layer |
| `registries/host_queue.yaml` | classes, floors, quiet minutes, root env name, planner caps |
| `tests/tools/test_host_queue_*.py` | see test_plan.md |
| `agent-working/staging_artifacts/<ticket>/rule_text_draft.md` | drafted rule text for delivery_process.md l.121 and the cards; NOT applied (goes in the C3 owner bundle via the planner) |

(Files over the ticket's estimate of 12 only by the vendored copies; counted once.)

## Python layer
- **ledger.py**: `with locked(root)` takes `flock` on `<root>/host_queue.lock` (60 s wait, like `hq_locked`), reads rows, and `set_status(id, status, approved_at)` rewrites with the same awk-equivalent rules (tabs/newlines in values replaced, empty = `-`, write temp then `mv`, 14 columns, same header). Never creates a row (only `host_ask.sh` does) and never touches columns other than 7 and 12.
- **config.py**: loads `registries/host_queue.yaml` (classes measure | light | heavy by what a kit runs; floors 3500 MB start / 2G kill; quiet minutes 0-9; planner cap 60 min, MemoryMax 2G provisional; rpg-reviewed patterns: `rpg_measure`, SimQ, hash, gate, probe, `*_spy`, rpg-lane seats).
- **ext.py**: `<root>/host_queue_ext.tsv`, keyed by job id, first line `#schema=1` then the header; columns id, class, approver_role, approver_instance, approval_path (rpg|planner|standing), standing_id, approved_sha, pruned_at, pruned_bytes. Read and written under the same flock. v5 never reads it. Prune treats it with the ledger (removes the row only when the job folder is pruned, after logging).
- **approve.py**: `approve(id, approver)`:
  1. Approver comes from the session binding (`CLAUDE_CODE_SESSION_ID` → state bindings → role → roster). Missing or unreadable binding refuses; it never falls back to `SEAT`. A role with `lifetime: per_ticket` refuses (the field arrives with C1; absent = long_lived, tested with a fixture roster).
  2. Classify the kit statically (class by what it runs). Measure/sim/probe/behaviour, rpg-lane kits, testing kit #2, any job that fails a limit check: only `rpg-planner` may approve (this module refuses any other; `host_approve.sh` stays rpg-planner's own path and is not wrapped).
  3. Planner path (plain non-measure): approver is the asking seat's own planner. Static checks: a systemd scope with MemoryMax <= 2G and timeout <= 60 min; writes only under `host_runs/<id>` and its own worktree; `rpg_host_gate` before each heavy step; no start in :00-:09 is v5's job; no measure job asked, approved or running at approval time; the 60-min cap applies only here.
  4. On pass: re-hash the kit against the ledger sha (as `host_approve.sh:119`), write status `approved` + approved time through `ledger.py`, add the ext row.
- **standing.py**: a standing approval is its own ext row (approver, wrapper sha, path roots, run id, phase, expiry at phase exit). `claim_matching(ask)` approves a newly asked job whose kit sha equals the wrapper sha and whose test paths lie inside the roots; otherwise refuses and the job goes through normal approval. Yields to any pending measure ask; a wrapper that calls rpg_measure, SimQ or `*_spy/_probe` sends the whole phase approval to rpg-planner. Expiry is checked on each use and by prune. Expiry lives only here (not in v5).
- **wait**: `cli wait <id> --max-wait N` calls `v5/host_wait.sh <id> N` and maps exit 3 to status `waiting_host` with the qNN id and console path; other exits pass through.
- **prune.py**: a `host_runs/<id>/` of a closed non-measure job older than 14 days is removed only if: class from the ext row (never from the folder name); not pre-port (no ext row = counts as measure, kept; q1-q107 and any unrecorded job); the job's ticket is closed and its qNN is not cited in an open PR (looked up through `gh`, absent = refuse to prune); no `keep: <ref>` file in the folder. Each prune appends a log line (id, bytes) and the ext row's pruned_at/pruned_bytes. It touches only `host_runs/<id>`.
- **install.py**: verifies `v5/SHA256SUMS`, then copies the 9 files into the root (refuses if a destination file differs and `--force` is absent; reports sha per file). `--dry-run` runs the vendored `host_runner.sh --dry-run` against the installed copy (the rpg dry-run cases, AC1).
- **Rule text, holder id**: rule text is drafted only. "The holder's job id is exported" (epic plan C3) cannot be done without editing `busy_gate.sh` (v4 byte copy): not in this ticket; reviewers to confirm it moves to C3b with the gate version change.

## Out of scope / open gaps (not added; planner takes to the lead)
No runner timeout or MemoryMax, no approval expiry in v5, no aging or head-of-line skipping, no retry of a stopped job. No switch of the live queue (a switch at an empty queue is scheduled by the planner with rpg-planner after merge); no busy_gate v5-light (C3b); no per-job cwd/env allow-list (C3c).

## Revert
Delete the Python layer and the registry file; the live queue keeps using `/mnt/data2/rpg-measure/lib/` which this ticket never touches.

## Questions for reviewers
- rpg-planner: (1) does vendoring + install meet your "byte for byte" condition (shas table; the repo copies are the cited versions after the switch); (2) is a second writer (Python, same flock, same columns and format) on your live ledger acceptable; (3) is the static planner-path check enough with no runner timeout.
- testing-planner: the class table and approval split (kit #1/#3 planner path, kit #2 rpg), and the test plan.
- architecture-reviewer (design-fit): the new sidecar durable record (location, lifecycle, one-use-case coupling) and the shared lock across a bash and a Python writer.
