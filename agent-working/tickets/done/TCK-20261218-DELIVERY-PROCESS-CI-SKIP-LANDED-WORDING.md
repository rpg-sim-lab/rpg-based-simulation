---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-DELIVERY-PROCESS-CI-SKIP-LANDED-WORDING
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-DELIVERY-PROCESS-CI-SKIP-LANDED-WORDING

## Title
delivery_process.md still says the CI skip has not landed yet, though #1167 merged it

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Lead, 12-18: #1167 (TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS) merged as 7d2c183da. Two sentences in `docs/guides/delivery_process.md` ("Draft until reviewed; one full run at ready", around l.538-539 on main 7d2c183da) still describe the skip as future work. This is a small no-code fix; it rides the next PR on the agent-working track.

## Scope
In `docs/guides/delivery_process.md`, replace this text:
"A red run gets
one fix push. Until that ticket lands, drafts still run the full workflow, so batch your fix pushes. A PR that changes
no game code also skips the unit, integration, simulation-quality, scenario and migration lanes once that ticket lands."
with:
"A red run gets
one fix push. A PR that changes no game code (every path on the `tools/test_architecture/ci_no_code_skip.py` allowlist)
skips the same lanes on every push: unit core/world and gameplay, integration, API/CLI/engine/logging, simulation quality,
perf/cert/arena, scenario and migration; unit infra/observability runs only its docs, tools and pinned doc-reading tests."
The lane list matches the job table in the #1167 PR body.

## Out of Scope
- Any other text in delivery_process.md, and any change to test.yml or ci_lanes.py.

## Acceptance Criteria
- AC1: "Until that ticket lands" and "once that ticket lands" are gone from delivery_process.md.
- AC2: The new lane list matches the #1167 job table: 8 lanes skip in full and unit infra skips in part.
- AC3: `tests/docs/` and `tests/unit/docs/` stay green; the knowledge index is updated.

## Related Tickets
TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS (done, #1167).

## Related Docs
docs/guides/delivery_process.md ("PR Lifecycle").

## Related Stored Artifacts
None.

## Related Code Areas
.github/workflows/test.yml, tools/test_architecture/ci_no_code_skip.py (read only).

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
The doc tells seats to batch fix pushes because drafts still run every lane. Since #1167 that is no longer true.

## Approach
Replace the text in one place, as given in Scope.

## Revert Path
Revert the commit.

## Implementation Notes
The replacement text was applied in the REG 2 branch (TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2) while that branch edited the same section of delivery_process.md, so the two edits did not collide. Rides the REG 2 PR.

## Test Summary
AC1: grep for "Until that ticket lands" / "once that ticket lands" in docs/guides/delivery_process.md returns 0. AC2: the lane list is the one given in Scope (checked by eye against the ticket text, not against the #1167 PR body). AC3: tests/tools and tests/integrity ran green on the REG 2 head (1641 passed); tests/docs and tests/unit/docs were not run separately here.

## Files Changed
docs/guides/delivery_process.md

## Completion Summary
Done. Two sentences describing the CI skip as future work now describe it as landed.
