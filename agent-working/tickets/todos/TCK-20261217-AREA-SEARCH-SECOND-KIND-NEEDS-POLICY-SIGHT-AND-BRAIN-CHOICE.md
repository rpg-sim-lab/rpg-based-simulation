---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE
phase: open
date: 2026-12-17
tags: [cognition, architecture]
---

# TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE

## Title
Before an area search gets a second intent kind, its sight check moves into the policy and the brain picks the search across kinds

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 5; src 40-120; layers 1

## Request Summary
The owner confirmed the neutral AreaSearch design of PR #1154 (TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES) on #1093 7800077363, with a tripwire: a test fails if `SearchIntentKind` gets a second value before the two deferrals below are done. This ticket is the deferral; the tripwire test names it. Source: rpg-planner design review, `.claude/handover/drafts/rpg-planner-s3-neutral-areasearch-design-review.md` (main checkout), items 2 and 3. Filed by rpg-planner 2026-12-17.

## Scope
1. The "looked at" sight check (`known_places.py`: `search_probe(..., (CLASS_NODE,))`, `_vein_perceived`) becomes a fourth `SearchPolicy` field, supplied per kind. MATERIAL keeps its current vein check.
2. The choice of one search across intent kinds comes from the brain: the goal or blocker that wants each search is scored, and the winner holds the selection across kinds until it is searched or given up (today `_selected_key` takes the first kind in enum order, and `_held_region` holds the selection within one kind only).
3. Remove or relax the tripwire test once 1 and 2 land, in the same PR that adds the second kind or before it. In the same change, remove the state-digest allowlist pin on `area_searches[].intent_kind` (testing-planner ruling 2026-12-17; or the probe's coming "constant" status covers it).
4. Fresh-eyes NOTEs on #1154 (PR comment 7801760151), deferred here:
   a. ch04 (around :154-155) gets the two limits lines (material-only sight check; enum order across kinds) and "pair" becomes "triple".
   b. Add a stub-policy test through `with_area_searches` that swaps `wanted`/`selected`, so a lifecycle coupled to the material policy fails.
   c. `_taken_up` and `_held_region` (`lead_search.py:113,120`) hardcode MATERIAL inside the material policy section; the second kind gets its own or they become kind-parameterised.
   d. The key `kind:subject@region` is ambiguous if an id contains `@`; decide escaping or a tuple key before any code parses it.
5. `selected_lead(state, entity, material)` in `src/engine/lead_search.py` (main f5eabfcb3, :144) is a material-only seam that the decision layer calls (`src/ai/goals/told_area.py`). It is generalised or moved into the policy when a second kind lands (owner catch #2 on #1154, accepted under P8; #1093 7802162632).

## Out of Scope
- Adding a second intent kind itself (its own ticket, with a plan-stage design review).
- Moving targets (people, quarry): searches are for fixed things only (owner-accepted scope, #1093 7800077363).

## Acceptance Criteria
- A second kind can declare its own sight check without touching the lifecycle.
- With two kinds open on one body, the selected search follows the brain's scores, and a held selection is not taken by another kind's search because of enum order; unit tests cover both.
- State hash unchanged on the gate worlds while MATERIAL is the only kind.
- Docs §2.275 limits lines updated; the parity ledger entry is updated.

## Related Tickets
TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (PR #1154); TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS; cognition C2/C3 tickets (first material-need trigger).

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.275; docs/world_rules/design_principles.md (P1, P2, P6).

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/lead_search.py; src/engine/known_places.py; src/core/cognition.py; src/ai/goals/told_area.py.

## Assumptions / Open Questions
- How the brain scores competing searches depends on the cognition milestone's scored-proposal design (#1093 7651336050). This ticket may land as part of that work.

## Durable state, lifecycle and clocks
No new durable record. `AreaSearch` keeps its key and fields; the selection hold may need a kind-neutral field (to be decided at the plan-stage design review).

## Problem
The record is neutral, but two parts of the search still assume a material search: the sight check and the order across kinds.

## Approach
Policy-supplied sight check; brain-scored selection with a cross-kind hold; plan-stage design review before code.

## Revert Path
Revert the PR; MATERIAL-only behaviour is unchanged by design.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
