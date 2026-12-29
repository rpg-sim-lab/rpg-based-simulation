---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-DAILY-REPORT-WARNS-ONLY-WHERE-SOMEONE-MUST-ACT
phase: done
date: 2026-12-29
tags: [process-improvement, agent-monitoring]
---

# TCK-20261229-THE-DAILY-REPORT-WARNS-ONLY-WHERE-SOMEONE-MUST-ACT

## Title
The daily agent report no longer warns about waiting worker runs and a computer that is switched off, and old closing checks have an outcome

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 0

## Request Summary
Owner's reading of the first daily report, through lead-planner-u24 (2026-12-29): warn only where someone must act. A worker run that ends while its test waits is by design. The ubuntu host is switched off on purpose. 15 failed closing checks have no note. One parked ticket looks active.

## Scope
1. A run that ended with `waiting_host` is a number of its own and not a stopped run, also in day files already written.
2. A host under `switched_off` in the rules gets a plain line from its day on, and no warning.
3. An outcome for each of the 15 open closing checks.
4. The parked mcp 2.x ticket goes back to the waiting tickets.

## Out of Scope
The limits of the other warnings. TCK-20261023-PAIRED-ARMS-RUN-OFF-THE-SHARED-HOST (testing-planner's).

## Acceptance Criteria
1. A day with one waiting run and one question shows one stopped run and one waiting run.
2. The usual is counted the same way for old day files.
3. A switched-off host gives no warning from its day on; before that day, and for any other absent host, the warning stays.
4. `gate_ledger.py list --unresolved` is empty.

## Related Tickets
TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING, TCK-20261119-MCP-2X-MIGRATION-VISUAL-ASSETS-SEARCH-MCP-HEADROOM-AI

## Related Docs
docs/agent-monitoring/README.md ("Daily agent report")

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/agent-monitoring/ (daily report)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Warnings nobody can act on hide the ones that matter.

## Approach
Count waits apart, name switched-off hosts in the rules file, and settle the old checks once.

## Revert Path
Revert the commit.

## Implementation Notes
Outcomes of the 15 checks, read on 2026-12-29:
- 10 (nine tickets): the closing check was run again on today's state and passes, so the ledger derives `fixed_and_rerun`.
- 2: the pre-close part had been run after the ticket was already closed; the check passed soon after. `fixed_and_rerun`.
- 2: `overridden`. TCK-20260915-COMBAT-GATE-DOWNSTREAM-STARVATION-FACTION-AND-BOSS-GATE and TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX were closed without their plan, investigation and test plan, and that was never fixed.
- 1: `accepted`, a try with a made-up ticket id.

## Test Summary
The three test files of the daily report pass (light run); a rendered real day shows the waiting runs apart and no warning for the switched-off host.

## Files Changed
- `tools/agent-monitoring/daily_report_numbers.py`, `daily_report_render.py`, `daily_report_rules.json`
- `tests/tools/test_daily_agent_report.py`, `docs/agent-monitoring/README.md`
- the gate-verdict rows of this branch, the mcp 2.x ticket

## Completion Summary
Waiting worker runs are counted apart, a computer switched off on purpose is a plain line, and no failed closing check is without an outcome. Two old tickets are recorded as closed without their artifacts.
