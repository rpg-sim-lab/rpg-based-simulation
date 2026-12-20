---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER
artifact_type: investigation
tags: [ai, governance, delivery]
---

# Investigation

Trace of the FAIL-with-only-WARN rows (inspected 2026-12-19, W51 gate_verdicts, 22 rows with verdict FAIL and blocking false):
- 12 are `cli:done_checker_static` precheck rows with `post_close: true`. They have real FAIL parts. The precheck is non-blocking on an already-closed ticket by design (TCK-20261009-GATE-LEDGER-SELFCHECK-FALSE-UNRESOLVED-BLOCKS).
- 10 are Finalize rows with only PASS and WARN parts. Writer: `tools/gate_checks/done_checker_static.py` main(), `verdict="FAIL" if info["fail"] or reported else "PASS"`; `reported` = a report-only condition (`gate_verdicts.REPORT_ONLY_CONDITIONS`) said WARN where it would FAIL. Deliberate (TCK-20261208-DONE-CHECKER-BOOKKEEPING-CHECKS-REPORT-ONLY); documented in docs/agent-monitoring/schema.md `blocking` and `sub_results` rows.

Decision: option (ii). The row is right. The retro must read `blocking`, and show non-blocking FAIL rows as findings. Option (i) would hide report-only findings from `gate_ledger list` and the Gates table.

Reader of the problem: generate_retro.py "Gate Failure Breakdown" (~l.1575) uses `gate_counter` (run status via `_is_gate_fail`) only. The Run Summary row already cites the ledger via `_ledger_blocks` (TCK-20261018-RETRO-GATE-FAILURES-ROW-CITES-LEDGER); the breakdown section was left behind.
