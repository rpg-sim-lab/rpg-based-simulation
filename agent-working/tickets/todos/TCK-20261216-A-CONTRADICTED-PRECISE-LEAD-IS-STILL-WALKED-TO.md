---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-A-CONTRADICTED-PRECISE-LEAD-IS-STILL-WALKED-TO
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-A-CONTRADICTED-PRECISE-LEAD-IS-STILL-WALKED-TO

## Title
A contradicted (EXHAUSTED or tested) PRECISE location lead is still walked to: the coordinate-lead readers in ResolveBlockerScorer and the intelligence material route pick the first matching lead without reading its certainty

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 2

## Request Summary
Filed by rpg-planner from lane A's S3 finding (rpg-implementer, 2026-12-16, inspected). rpg-planner inspected one site: `src/ai/goals/scorers.py:343` (ResolveBlockerScorer) picks `next(l for l in entity.strategic.leads.values() if l.subject == blocker.subject and l.kind == 'location')` with no certainty or `tested` check, then parses its `x,y` detail. The intelligence material route (`src/systems/strategic_systems/intelligence.py` ~:533) parses `match_lead.detail` the same way (lane A: no EXHAUSTED skip). Other readers (detour.py:90, intelligence confirm at :313, phase.py, contradiction.py) do skip EXHAUSTED. So a lead the subject has already found false still sends it to the same tile.

The S3 ruling (rpg-designer, 2026-12-16, relayed under TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES) is the general rule: "a lead about a fixed place ends on contradiction or on its searched mark, never on age alone". These two readers break the first half for PRECISE leads.

## Scope
1. Both coordinate-lead readers skip a lead that is EXHAUSTED or tested-and-failed, through one shared predicate (the one S3 uses), not a per-site check.
2. When several leads match a blocker, the choice is deterministic and prefers a live lead.
3. Unit tests: a contradicted PRECISE lead is not walked to by either reader; a live one still is; with a live and a contradicted lead for the same subject, the live one is chosen.
4. Bible ch04 lead-contradiction section and the LEG-RPG-150 / contradiction parity rows if their text says otherwise.

## Out of Scope
- Region (VAGUE/APPROXIMATE) leads and the decay rule: S3 (TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES).

## Acceptance Criteria
- No reader turns an EXHAUSTED or failed-test location lead into a destination; a static or unit test lists every location-lead reader and checks it uses the shared predicate.
- Measured before readiness on the 3 gate worlds (twin hash plus a count of walks to contradicted leads, base vs fix); any moved SimQ cell attributed here.

## Related Tickets
- TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES (found during it; S3's shared predicate)
- TCK-20260824-LEAD-CONTRADICTION-WIRING (the contradiction mechanism)
- TCK-20260509-STRAT-BLOCKER-RESOLUTION

## Related Docs
- docs/mechanics/04_strategic_cognition.md (Lead Contradiction Testing)
- docs/simulation/belief_and_detour_contract.md (LEG-RPG-150)

## Related Stored Artifacts
- None yet.

## Related Code Areas
- src/ai/goals/scorers.py:315-350 (ResolveBlockerScorer)
- src/systems/strategic_systems/intelligence.py (material route, ~:520-540)

## Assumptions / Open Questions
- Restores the stated contradiction rule, so no owner ask. Dispatch after S3 merges (it reuses S3's predicate) and under the M1 pickup rule (#1093 7609112756): it is M1-adjacent (item 4 place-finding), rpg-planner decides at S3 merge.

## Durable state, lifecycle and clocks
None new: reads existing LeadState certainty/tested fields.

## Problem
Two coordinate-lead readers ignore lead certainty, so a contradicted lead keeps sending the subject to a tile it already found empty.

## Approach
Route both readers through S3's shared live-lead predicate.

## Revert Path
Revert the one commit; no data or state migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
