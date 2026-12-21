---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261218-STALE-HYBRID-RETRIEVAL-CITES-AND-P6-SECOND-CONSUMER-LINE
phase: done
date: 2026-12-18
tags: [documentation]
---

# TCK-20261218-STALE-HYBRID-RETRIEVAL-CITES-AND-P6-SECOND-CONSUMER-LINE

## Title
The parity ledger cites the current hybrid retrieval lines and P6 asks for named second consumers again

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
files 2; src 0; layers 0

## Request Summary
Two small docs fixes queued in the rpg-planner handover: (a) agent-working-planner-u24 reported that the line ranges in the infrastructure ledger's `tools/hybrid_retrieval.py` v2_evidence went stale after #1163 (0fa906562); (b) lead-planner-u24's review nit on #1157: the P6 check "names likely second consumers" was dropped from docs/world_rules/design_principles.md.

## Scope
1. docs/parity_ledger/infrastructure.yaml, the hybrid retrieval entry's v2_evidence: 59-76 -> 67-84, 104-120 -> 112-128, 127-150 -> 190-213, 164-183 -> 227-246, 193-210 -> 256-273, 224-317 -> 287-402.
2. docs/world_rules/design_principles.md P6: add the check "Does the plan name the likely second consumers, so the reviewer can check them?" (it matches the owner's design-review summary field "named future consumers", #1093 7799831239).

## Out of Scope
Any change to status, test_path or wording of the ledger entry; other P-sections.

## Acceptance Criteria
1. Each new range starts at the same def/class on main that the old range started at before 0fa906562 and covers the same body span (checked by reading both revisions).
2. P6 carries the second-consumer check.
3. tests/docs passes (GitHub CI); frontmatter valid.

## Related Tickets
- TCK-20261217 filings of #1157 (design_principles.md origin)

## Related Docs
- docs/parity_ledger/infrastructure.yaml
- docs/world_rules/design_principles.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/hybrid_retrieval.py (cited only, not changed).

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: docs only.

## Problem
Stale line cites send a reviewer to the wrong code; P6 lost the check that makes a plan name its second consumers.

## Approach
Shift each range to the current def/class position (verified on main 7d3521e06); add one check line to P6.

## Revert Path
Revert the doc commit.

## Implementation Notes
Old ranges and new ranges both end one line before each function's final line in the same places (e.g. 76 = last loop line, 84 = the same line now), so the cites keep the original author's spans.

## Test Summary
Docs only; tests/docs runs in CI.

## Files Changed
- docs/parity_ledger/infrastructure.yaml
- docs/world_rules/design_principles.md

## Completion Summary
Both fixes applied on branch rpg-planner-filings-after-1164.
