---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261217-SIMULATION-DESIGN-PRINCIPLES-PAGE
phase: done
date: 2026-12-17
tags: [architecture, cognition]
---

# TCK-20261217-SIMULATION-DESIGN-PRINCIPLES-PAGE

## Title
Publish the owner-confirmed simulation design principles page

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
files 3; src 0; layers 1

## Request Summary
Owner decision #1093 7800006115: rpg-planner drafts a one-page design-principles doc from the owner's rulings, and architecture review checks plans against it. The owner approved publishing it as docs/world_rules/design_principles.md (#1093 7800115598, relayed by lead-planner-u24).

## Scope
- docs/world_rules/design_principles.md: P1-P9, each with its ruling ids, a check and an example.
- docs/world_rules/README.md: a pointer to the page.

## Out of Scope
- The architecture-reviewer upgrade and its trigger rule (agent-working-designer).
- Any new rule: the page only distils existing owner rulings.

## Acceptance Criteria
- Every principle cites at least one owner comment id, and each id was fetched and read.
- Frontmatter is valid; the knowledge index is updated.

## Related Tickets
TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (#1154, bad example for P6); TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE.

## Related Docs
agent-working/lead/rules_in_force.md; docs/world_rules/README.md.

## Related Stored Artifacts
Draft: main checkout .claude/handover/drafts/rpg-planner-simulation-design-principles-draft.md.

## Related Code Areas
None (docs only).

## Assumptions / Open Questions
- P7 cites #715 6997644382 (fetched: owner 11-19, all simulation configuration lives in a file).

## Durable state, lifecycle and clocks
None.

## Problem
The owner's design rulings were spread over #715, #1045 and #1093, so a reviewer had no single page with checks to apply.

## Approach
Distil the rulings into nine principles, each with a check and an example; publish the page next to the world-rule catalogue.

## Revert Path
Delete the page and the README pointer.

## Implementation Notes
Ruling ids were read via gh api on 2026-12-17: 7548260204, 7572551320, 7651336050, 7651559173, 7651419538, 7074277591, 6966949325, 7074514233, 7799757328, 7505730069, 7572628217, 7131896269, 7800006115. The rules_in_force realism row had a wrong id; lead-planner-u24 fixed it.

## Test Summary
validate_frontmatter on both docs; no code changed.

## Files Changed
docs/world_rules/design_principles.md (new); docs/world_rules/README.md.

## Completion Summary
Published docs/world_rules/design_principles.md (P1-P9) with a README pointer. Docs only; the knowledge index and the registry were regenerated.
