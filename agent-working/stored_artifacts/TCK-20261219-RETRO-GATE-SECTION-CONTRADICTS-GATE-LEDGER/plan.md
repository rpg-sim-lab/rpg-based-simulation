---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER
artifact_type: plan
tags: [ai, governance, delivery]
---

# Plan
1. `gate_ledger.py`: add `blocking_breakdown(rows, week)` returning, over the resolved view of the week, blocking FAIL counts per `gate_id` and per failing sub-check with its `sub_reasons` class, and the count of non-blocking FAIL rows. Pure function, no writes.
2. `generate_retro.py` "Gate Failure Breakdown": when the ledger window exists, render (a) a table of blocking FAILs per gate / sub-check / reason class, (b) one line "N non-blocking FAIL rows (report-only or post-close; not blocks)", (c) the run-status table, renamed "Runs that ended in a gate failure (run status)". The text "No gate failures this period" is printed only when the ledger window has no FAIL row at all and no run ended in a gate failure. A week with non-DONE runs but no ledger FAIL prints the run-status table alone. No ledger window: current run-status behaviour, labelled "(no gate ledger for this window)".
3. Docs: docs/agent-monitoring/README.md, a line on the section; schema.md unchanged (it already documents the FAIL/blocking pair).
4. Tests in tests/tools: synthetic ledgers for the three cases, plus the regenerated W51 acceptance check (14 ticket_not_staged, 10 registry_stale_on_disk). Hand-authored Notes preserved (existing mechanism, covered by a regeneration check).
Out of scope: any gate rule; the writer (decision ii).

## Planner points folded (v2)
- The section splits ledger rows three ways, per gate and per sub-check with sub_reasons: blocking FAILs (W51 must show the 24 registry_entry_regenerated blocks: 14 ticket_not_staged, 10 registry_stale_on_disk); non-blocking FAIL findings (post-close precheck, report-only WARN), shown separately; the run-status count under its own label.
- Tests add a case with only non-blocking FAILs: the section shows the findings line and never says "no gate failures". By-hand mutant: count by `verdict` only, so non-blocking rows count as blocks; the blocking-count test must fail.
- After the code, regenerate W51 on this branch with a host slot ask (generate_retro imports no src, ask anyway). Record the before and after section text in the ticket. Check that generate_retro keeps the stamped Notes entry in RETRO-2026-W51.md; if it does not, stop and report.
- Docs note goes in docs/agent-monitoring/README.md only; no new file.
