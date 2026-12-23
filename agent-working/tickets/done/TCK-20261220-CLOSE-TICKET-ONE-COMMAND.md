---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261220-CLOSE-TICKET-ONE-COMMAND
phase: done
date: 2026-12-20
tags: [process-improvement, agent-monitoring]
---

# TCK-20261220-CLOSE-TICKET-ONE-COMMAND

## Title
R10: a hand-orchestrated close takes five separate commands; one close_ticket.py runs them all and prints one verdict

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC, re-scoped to the agent-working process optimization (owner #1093 7884003786, D1-D6). WS0 review: agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (614483b96). Retire row of owner #1093 7884291197 (bundle 2); follows the owner's 7-step retirement contract: cost, replacement + source, proof normal + failure, parallel run where practical, nothing required lost, retire, tested rollback. Filed by agent-working-planner-u24.

## Scope
tools/gate_checks/close_ticket.py (or tools/agent-monitoring/): runs record_hand_orchestrated_closure (or checks it ran), record_review (standard tier, when a review ref is given), done_checker_static, mechanism_registry_changed_code_check and docs_search; keeps each tool's own result and output, prints one overall verdict, exits non-zero iff a blocking check fails (advisories stay report-only). The five tools stay callable on their own and unchanged.

## Out of Scope
RPG code and measurement; the C1 worker lifecycle (D3); any permission, deny-list, gate-policy or role change except the owner item named here.

## Acceptance Criteria
1. Per-check result lines + one verdict; exit status matches (owner condition). 2. A failing blocking check -> non-zero; advisory WARN -> zero. 3. Each tool unchanged and callable alone (regression). 4. Parallel run: next 3 closes use both paths, results compared and recorded. 5. Tests incl. a tool crashing (reported as FAIL, not hidden).

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/gate_checks/, tools/agent-monitoring/, tests/tools/

## Assumptions / Open Questions
CLAUDE.md wording for this row goes in TCK-20261220-CLAUDE-MD-RETIRE-WORDING (one owner diff), not here.

## Durable state, lifecycle and clocks
None: orchestrates existing tools.

## Problem
Five manual close steps, each with its own CLAUDE.md text; 6 HAND-ORCH tickets on missed steps.

## Approach
Thin orchestrator over the five tools.

## Revert Path
Revert; the five tools are untouched, so the old path works as before.

## Implementation Notes
- `tools/gate_checks/close_ticket.py` calls the five scripts as subprocesses; none of them changed. Mechanism check and docs search always exit 0, so their results are read from the drift line and the MARKER JSON; no result is a FAIL.
- The ticket is moved to `done/` by hand first, as before.

## Test Summary
- `tests/tools/test_close_ticket.py`: 20 passed (light run). With the paths, orphan and file-name guards, before the import fix: 52 passed.
- AC4 comparison 1 of 3 (2026-12-22, TCK-20261220-HOOK-ADVISORIES-ONCE-PER-VALUE, already closed): the command and the separate tools agree (done-checker PASS, 0 drift, no required docs, 14 candidates). It also found a defect the tests missed: run as a script, a system `validate` package shadowed the repo module; fixed, with a test.
- AC4 comparisons 2 and 3: not done yet (planner: hold the ticket open until both exist). Comparison 1 skipped the record step, so the step that writes is not yet compared. Comparison 2 is the lazy conftest close, comparison 3 the R11 close.
- AC4 comparison 3 (2026-12-22, TCK-20261220-ARTIFACTS-ONE-LOCATION, script copied into that tree, not committed): the record step ran through the command (1 run, 11 events, 1 pending working-log row, 1 closure record); mechanism and docs search agree with separate runs. It did not cover done-checker's precheck: the CLI skips it for a ticket in done/, so the blocking frontmatter check never ran and the command printed PASS (frontmatter checked by hand). Fixed here: the command runs validate_frontmatter.py on the ticket and its artifacts. The ticket location consistency check inside done-checker's frontmatter_valid was also not run then; the command now runs it, next to the ticket's frontmatter check.
- Review of 635593c27: a skipped record step now names the ignored arguments; the reopened-ticket limit is in the docstring and README. 21 passed (light).
- AC4 comparison 2 (2026-12-22, TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT, script copied from d94eb9aaf into that tree, not committed): the record step ran through the command (1 run, 11 events, 1 pending working-log row, 1 closure record; record review skipped, no review comment yet), exit 0, verdict PASS. Run separately afterwards: done-checker PASS with the same one advisory WARN, mechanism check 0 drift / 1 replaced, docs search the same required doc and 12 candidates, frontmatter valid. All agree. Comparisons 1 to 3 now exist.
- Close, after merging main (6dbcbc6f8; one conflict in docs/agent-monitoring/README.md, both sections kept): light run of `test_close_ticket.py`, the paths guard, the monitoring store tests and the README and gate CLI tests; all passed. This close runs through the command itself. Its first run exited 1 with `FAIL frontmatter artifacts` (the three artifacts lacked `artifact_type`, a real defect that done-checker's own run did not report); the field was added and the command run again (record step skipped as already recorded): PASS.

## Files Changed
- tools/gate_checks/close_ticket.py
- tests/tools/test_close_ticket.py
- docs/agent-monitoring/README.md

## Completion Summary
`tools/gate_checks/close_ticket.py` runs a hand close's five tools and prints one verdict; the tools are unchanged and still run alone. AC4's three parallel closes are recorded above.
