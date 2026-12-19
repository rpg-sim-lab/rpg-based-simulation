---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER
phase: done
date: 2026-12-19
tags: [ai, governance, delivery]
---

# TCK-20261219-RETRO-GATE-SECTION-CONTRADICTS-GATE-LEDGER

## Title
The retro's "Gate Failure Breakdown" says "no gate failures" while its gate table has 24 blocks, and some FAIL verdicts carry only WARN/NA parts

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
This is deep-retro finding 3 (TCK-20261219-DEEP-RETRO-W51-REPORT). The owner released it from the freeze on #1093 7859273444. RETRO-2026-W51.md says "_No gate failures this period._" while its own Gates table shows 24 blocking Finalize verdicts. W50 shows the same, with 10. Also, 10 W51 Finalize rows in gate_verdicts have `verdict: FAIL` with `blocking: false` and only WARN or NA sub-results.

## Scope
- `tools/agent-monitoring/generate_retro.py`: "Gate Failure Breakdown" (about l.1575) counts runs whose status is not DONE (`_is_gate_fail`, l.279). It never reads the gate ledger.
  - Make it read the week's gate_verdicts rows and count blocking FAILs per gate and per sub-check (with sub_reasons).
  - Keep the run-status count, under its own honest label.
  - The section must never say "no gate failures" while the ledger has a blocking FAIL.
- Find which writer sets `verdict: FAIL` on a row whose sub-results are all WARN or NA (the done_checker selfcheck path or gate_ledger.py), and decide:
  - (i) the writer derives the verdict from its sub-results, so FAIL needs a FAIL part; or
  - (ii) the row is right and the retro reads `blocking` and not `verdict`.
  The investigation picks one and records why.

## Out of Scope
- Changing which checks block, or any gate rule.
- The Finalize registry blocks themselves (REGISTRY 2 removes the stale-on-disk cause).

## Acceptance Criteria
- AC1: Regenerating RETRO-2026-W51 at the same data gives a Gate Failure Breakdown with the 24 registry_entry_regenerated blocks (14 ticket_not_staged, 10 registry_stale_on_disk). Hand-authored Notes are preserved.
- AC2: A test with a synthetic ledger. Blocking FAILs show up, a week with none says so, and a week with non-DONE runs but no ledger FAIL shows the run-status line, not "no gate failures".
- AC3: The FAIL-with-only-WARN/NA case is resolved per the chosen option, with a test.

## Related Tickets
TCK-20261219-DEEP-RETRO-W51-REPORT, TCK-20261007-RETRO-FAILURES-SECTION.

## Related Docs
docs/agent-monitoring/README.md, docs/agent-monitoring/schema.md (gate_verdicts).

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/generate_retro.py, tools/agent-monitoring/gate_ledger.py, tools/gate_checks/done_checker_static.py (read for the writer).

## Assumptions / Open Questions
- Option (i) vs (ii) is decided at investigation.

## Durable state, lifecycle and clocks
None new. The retro reads the existing gate_verdicts rows.

## Problem
tools/agent-monitoring/generate_retro.py:1575 (before the fix) printed "No gate failures this period" from run status while the ledger showed 24 blocks.

## Approach
Read the ledger in the summary, and make the FAIL label agree with its parts.

## Revert Path
Revert the PR.

## Implementation Notes
Decision (investigation): option (ii). The FAIL-with-only-WARN rows are deliberate (`done_checker_static.py` main(), report-only WARN recorded as a non-blocking FAIL; schema.md `blocking`); the retro reads `blocking`. Blocking verdicts are counted over every row in the window, so a block later fixed still counts, with an unresolved figure.

## Test Summary
Host slot 2026-12-19 (rpg-planner GO, HOST JOB ENDED rc=0), pytest 389 passed over tests/tools: session_settings_freshness, session_resolve_and_hook, gate_ledger, generate_retro, retro_notes, retro_failures, closure_recorder_phase_evidence and the new test_retro_gate_breakdown (7 tests). The first run failed the golden fixed-corpus test because the no-ledger case gained a label line; fixed by keeping that case unchanged. Mutant: counting blocks by `verdict` instead of `blocking` fails test_only_non_blocking_fails_show_as_findings_never_as_no_gate_failures.
W51 regeneration into /mnt/data2/tmp-u24/awr (scratch, repo untouched), Notes preserved (2944 chars kept).
Before: "_No gate failures this period._"
After: "Blocking FAIL verdicts in the gate ledger: 25 of 113 (of which still unresolved: 0)", table: registry_entry_regenerated / ticket_not_staged 14, registry_stale_on_disk 11; "Non-blocking FAIL findings: 22 verdict rows ...". AC1 said 24 (14 + 10): the 11th stale block is a later row the report predates (63 runs now against 60 at its last note), so the section agrees with the ledger as of today.

## Files Changed
tools/agent-monitoring/gate_ledger.py (blocking_breakdown), tools/agent-monitoring/generate_retro.py (section + _gate_breakdown), tests/tools/test_retro_gate_breakdown.py, docs/agent-monitoring/README.md, this ticket and its staging artifacts.

## Completion Summary
The retro's Gate Failure Breakdown now reads the gate ledger: blocking FAILs per gate, sub-check and reason class, non-blocking FAIL findings on their own line, and the run-status table under its own label. "No gate failures" prints only when the ledger has no FAIL row and no run ended in a gate failure. No-ledger windows are byte-identical to before. W51 regenerated in scratch shows 25 blocks (14 ticket_not_staged + 11 registry_stale_on_disk) against AC1's 24 (14 + 10): the 11th is a row newer than the report. Option (ii) chosen; no writer change. Known limit: a verdict with several failing sub-checks counts once in each part.

