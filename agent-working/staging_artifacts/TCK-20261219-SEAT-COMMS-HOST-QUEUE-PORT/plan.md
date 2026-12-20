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
  4. On pass: re-hash the kit against the ledger sha (as `host_approve.sh:18`), write status `approved` + approved time through `ledger.py`, add the ext row.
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

## Revision 2 (12-20): reviewer verdicts folded in
rpg-planner (approve with conditions) and architecture-reviewer (OK with changes). These override the sections above.
1. **SHA table = live copies:** a test asserts `v5/SHA256SUMS` equals the shas of the live `/mnt/data2/rpg-measure/lib/` copies (busy_gate.sh must be b1b1bafc...; skips with a reason where the live dir is absent); the table goes in the PR body. `install` never runs against the live root in this ticket; the switch is later, at an empty queue, scheduled with rpg-planner, with a dry run of the installed copy.
2. **ledger.py rules:** Python opens `host_queue.lock` with append mode on the same path string and waits 60 s (the wait is a parameter so tests run fast), then fails cleanly writing nothing. Writes: temp file in the same directory, fsync, `os.replace`; unmatched lines copied byte for byte (missing trailing newline, CRLF kept); value rules as `hq_set_unlocked` (tab/newline to space, empty to `-`); only columns 7 and 12; never creates a row; stale `host_queue.tsv.tmp.*` of a crashed bash writer ignored; a duplicate id updates all matches like awk. The header and the 14-column count are compared against the vendored `host_queue_common.sh` text at test and install time (a v6 copy fails loudly).
3. **Tests added:** race against a real runner claim AND a concurrent `host_ask.sh` append; golden test that every row Python does not touch (header included) is byte-identical after its write; lock held by bash, Python waits then fails at the timeout writing nothing; bash `rc 75` while Python holds the lock; killing the Python writer between temp write and replace leaves the ledger intact; no `host_queue.tsv.tmp.*` left over; fixtures with an empty field, several `-`, header-only file and no trailing newline; crash between the ext write and the ledger write.
4. **Sidecars split (F1):** `host_queue_ext.tsv` holds one record kind (per-job), key job id, first line `#schema=1`. Standing approvals go to their own file `host_queue_standing.tsv` (own `#schema=1`, key standing id). Higher or missing schema version, or an unparseable file: fail closed (read as "no rows"; so no approval, no prune: kept). Write order in approve: ext row first, then ledger status, one lock hold (a crash leaves an ext row for an unapproved job, harmless). "No ext row = measure" is the normal state of every job rpg-planner approves with `host_approve.sh` and of every pre-port job: class is set at approval time by the Python approver only; prune deletes only what an ext row proves non-measure. pruned_at/pruned_bytes in the approval record is accepted coupling (one owner, one tool).
5. **Approver identity:** refuse, each with its own message and test: `CLAUDE_CODE_SESSION_ID` unset; no binding for that id; binding to a role not in the roster; roster read error; the asking seat has no planner in the roster. Identity is "binding of the calling session", not authentication; the ext row stores role and instance. Interim gap (C1 adds `lifetime`): an absent field reads as long_lived, so a per_ticket seat is not refused until C1 lands; stated in the ticket Out of Scope, and a test fails if the roster schema gains `lifetime` and this module does not read it.
6. **Planner-path static check (tightened, rpg-planner + F11/F12):** syntactic and conservative. Accept only: one top-level `timeout <= 3600` around the whole job, OR the sum of all step timeouts <= 60 min; plus `systemd-run --scope -p MemoryMax=<=2G` on every python/pytest step and `rpg_host_gate` before each one. Anything unparsable, variable-expanded or sourced limits: refuse (tests). Keep "no measure job asked, approved or running at approval time" exactly. The :00-:09 rule stays v5's job (not duplicated). Residual risk (a runaway job holds the head of line; the check proves text, not behaviour) goes in the PR body and the owner bundle as the known gap "no runner-level timeout or MemoryMax in v5 (C3b)".
7. **prune.py is an automatic data delete:** it ships with `--dry-run` as the default (lists only; deleting needs an explicit `--apply`, which refuses until the policy is recorded as owner-approved). The prune policy (14 days, conditions, log) goes in the owner bundle via the planner and lead; until approved nothing is deleted.
8. **Holder job id export** moves to C3b with the busy_gate version change (rpg-planner agreed).

## Revision 3 (12-20): testing-planner review (R1-R5, N1-N4); overrides earlier text
- **R1 classify by invoked commands, not text substrings.** The classifier tokenizes the kit into commands (shell-aware, comments and strings skipped) and matches the command word or the script path of a step. `rpg_host_gate` (the required guard) and test files such as `state_digest_probe.py` that only appear as pytest arguments never mark a kit as measure. Rpg-only: a step invoking `rpg_measure`, a SimQ entry point, a script named `*_spy` or `*_probe`, or any rpg-lane kit. Fixtures: a kit #3-shaped kit (`rpg_host_gate` + pytest over `tests/architecture` and `tests/mechanic_scenarios`) is planner-path; a kit invoking an rpg `*_probe`/`*_spy` script or `rpg_measure` is rpg-only.
- **R2 behaviour-kit invocations:** planner path only when `--config` names a literal, readable file whose `stages` list is a subset of {static, tests}. A cells stage, a missing or variable config path or an unreadable file: rpg-planner. One test per case.
- **R3 every step is a heavy step unless allowlisted.** The allowlist of non-python commands (echo, cp, mkdir, sha256sum, git rev-parse, ...) is in `registries/host_queue.yaml`. `uv run pytest`, `python -m pytest`, `.venv/bin/pytest` and a bash script that calls python are python steps and need the scope and `rpg_host_gate`. MemoryMax parsed in `2G`, `2048M` and byte forms; `infinity` refused. timeout parsed in `3600`, `60m`, `1h` forms, with `-k`; for the sum rule a step with no timeout of its own fails the sum.
- **R4 no host path in tracked files, tests included.** The SHA-table-vs-live-copies test reads the live root from the env var named in `registries/host_queue.yaml` and skips with a reason when it is unset. The "no `/mnt/` literal" test covers `tools/sessions/host_queue/*.py`, the yaml and `tests/tools/test_host_queue_*` (vendored v5 excluded).
- **R5 standing approval backstop.** Each `host_queue_standing.tsv` row also carries `expires_at` (at most 24 h after granting) and the approval ends at the earlier of phase exit and `expires_at`; `cli revoke <standing_id>` ends it at once; both tested. The roots are read from the kit's own path list the same conservative way: unparsable means no claim.
- **N1:** the race test runs a fixed 20 rounds of 8 Python approvals against a real runner claim loop and `host_ask.sh` appends, asserting invariants only; it needs `flock` (util-linux, on the ubuntu runner) and skips with a reason without it. **N2:** the dry-run case skips on CI; its host run id goes in the PR body labelled executed, with its rc and the .out last line. **N3:** MemoryMax 2G stays provisional for kit #3; a refusal is the safe outcome until the kit #3 run reports its peak. **N4:** every refusal message names its rule (cap, MemoryMax, measure-active, approver, class).
