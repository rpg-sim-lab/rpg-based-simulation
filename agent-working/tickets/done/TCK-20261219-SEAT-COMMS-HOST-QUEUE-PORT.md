---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT

## Title
Port rpg-planner's host queue into the repo byte for byte, with planner-path approval, standing per-phase approval and prune rules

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
files 12; src 0; layers 1

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. Owner approval #1093 7865194672 (plan 19902700f; D1 b, D2 b, D3 yes, D4 b), on decisions 7864997584 and 7865004854.

## Scope
Plan C3 at 19902700f, all conditions as written there: byte-for-byte copies of host_ask/host_approve/host_wait, host_runner v5, busy_gate.sh v4 (runner and kits), busy_gate_with_light_jobs.sh (kits only), rpg_light.sh; registries/host_queue.yaml for classes, floors and the queue root (env or flag, no host path in tracked code); approval paths (rpg-planner reviews measure/sim/probe/behaviour/rpg-lane kits and testing kit #2; the asking seat's planner approves plain non-measure jobs under the limits); standing per-phase approval as a ledger row with expiry; approver from the session binding, fail closed, refused for per_ticket roles; 60-min cap only on the planner path; --max-wait leading to waiting_host; prune rules; holder job id exported; rule text in delivery_process.md l.121 and the cards. Switch at an empty queue, never two queues side by side. Reviews: rpg-planner, testing-planner.

## Out of Scope
busy_gate v5-light switch (C3b), per-job cwd and environment allow-list (C3c).

## Acceptance Criteria
AC1: the rpg dry-run cases pass on the ported copies with byte-identical scripts. AC2: refusal tests (no MemoryMax or timeout on the planner path, pending measure ask, per_ticket approver, missing binding). AC3: standing approval claims matching jobs and refuses a path outside its roots. AC4: prune skips keep-marked, pre-port, open-ticket and PR-cited folders and logs each prune with its size.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC (parent); sequence in SEQUENCE.md of this folder.

## Related Docs
agent-working/staging_artifacts/TCK-20261219-SEAT-COMMUNICATION-EPIC/plan.md @ 19902700f; design_review_v1.md and design_review_v2.md in the same folder; docs/guides/cross_session_messages.md; docs/guides/agent_session_reset_boundaries.md

## Related Stored Artifacts
none

## Related Code Areas
tools/sessions/, tools/agent-monitoring/token_report.py, registries/session_roles.yaml

## Assumptions / Open Questions
The plan at 19902700f governs; any departure goes back to the planner before code.

## Durable state, lifecycle and clocks
N/A: no src change. Process state (run records, status lines, queue ledger) has its location and lifecycle in plan section 1.4 and C3.

## Problem
The host queue lives outside the repo, every job needs rpg-planner's approval, and other seats still ask by message.

## Approach
Port it with its behaviour, add the planner path.

## Revert Path
Switch the runner back to the lib/ copies, which stay as the cited versions.

## Implementation Notes
- v5 shell scripts are vendored byte-identical in `tools/sessions/host_queue/v5/` (SHA table `SHA256SUMS`); `cli verify` with `HOST_QUEUE_LIVE_LIB=/mnt/data2/rpg-measure/lib` reports "vendored files verified" (busy_gate `b1b1bafc`). Nothing was installed on the live queue root.
- Python layer: ledger (flock-compatible, writes only the status, last and approved columns), ext and standing sidecars (`#schema=1`), a conservative static kit classifier, identity from session bindings, approve, prune, and a CLI.
- Fix round: the classifier skips a `for`/`select` header (a `$( )` in it is refused, a same-line `do` body is still scanned); ruff 138 -> 0 on the host-queue files; mypy has only the old `resolve.py:66` and `guard.py:195` errors.
- Queue controls (fix round): `withdraw <id> --reason` (asker, its domain planner, or rpg-planner; only a job still asked or approved) and `before <id> --before <id> --reason` (rpg-planner only; two approved unclaimed jobs). Both run under the claim lock and write an audit row (`host_queue_audit.tsv`) before the ledger changes. A withdrawn row keeps its id with status `stopped` and a `last` text "withdrawn by ...", because v5 `host_wait.sh` only knows ended and stopped.
- rpg-planner SIGN-OFF (2026-12-20, cross-session message) on withdraw, before and the audit file, with conditions (a) a withdraw never deletes a line, (b) an audited `before` wins over a future priority sort for that pair, (c) withdraw accepts an asked row with no approval. All three are built and tested; plan Rev 4.1.
- Residual risk and named gaps: no cancel of a RUNNING job (C3b); v5 does not enforce priority or aging (no starvation limit); `before` is a file-order move until the priority runner lands; a runaway job holds the head of line (the classifier proves text, not behaviour; no runner-level timeout or MemoryMax in v5, C3b); holder job id is C3b.

## Test Summary
- q131 (kit #3 tests stage, earlier head): peak 1,317,352 KB RSS (1.26 GiB, `time -v`), about 0.7G under the 2G MemoryMax; 46:06 wall, rc 0 (testing-planner N3 evidence).
- q153 (head 34514fdac): 104 passed, rc 0 (all five host-queue test files: vendored, ledger, classify, approve, control).
- q155 (head 8c120644a): 25 passed, rc 0 (control tests incl. the CLI tests and rpg-planner's three conditions).
- Ruff on the host-queue files: 138 -> 0. Mypy: 2 old errors on lines not added here.
- H6 control-to-test mapping: plan Revision 4 and 4.1.
- Known gap: no cancel of a RUNNING job (needs a runner change, C3b).
- Known gap: v5 does not enforce priority or aging, so there is no starvation limit; `before` is a file-order move until the priority runner lands (C3b).
- Known gap: no runner-level timeout or MemoryMax in v5; the classifier checks kit text, not behaviour; holder job id is C3b.

## Files Changed
tools/sessions/host_queue/** (python layer, v5 vendored copies and SHA256SUMS), registries/host_queue.yaml, tests/tools/test_host_queue_*.py, tests/tools/host_queue_support.py, plan under agent-working/staging_artifacts/

## Completion Summary
The host queue v5 scripts are vendored byte-identical and a Python layer adds typed ledger access, sidecars, a static kit classifier, identity-checked approval, prune, and the logged withdraw and move-before controls (rpg-planner signed off with three conditions, all built). 104 + 25 tests pass on the host. Named gaps: no cancel of a running job, no priority/aging enforcement, no runner-level timeout (C3b).
