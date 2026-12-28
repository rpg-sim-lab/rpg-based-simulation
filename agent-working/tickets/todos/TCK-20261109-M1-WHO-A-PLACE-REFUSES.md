---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-WHO-A-PLACE-REFUSES
phase: open
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-WHO-A-PLACE-REFUSES

## Title
A town refuses service on a record it holds against this person or a mark it can see, never on a faction label, and strangers are served (decision 68)

## Status
BLOCKED

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Roadmap §12.3 milestone 1, decision 68. BLOCKED on per-subject records (owner, 2026-10-23, #715 6356123802). It stays listed, but it is out of milestone 1's done list until those records exist (§12.5).

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Not startable until per-subject records exist.
2. When it starts: refusal reads only a record the place holds against the person (stole, attacked or left unpaid there) or a visible mark such as a wanted notice.
3. It covers meals, beds and repairs through the one shared admission path, at the choice and at delivery (folded in 2026-12-13 from TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING).
4. It replaces the faction check that selling and work shifts still make (`serves.py:46`), which decision 68 rejects: today an orc may buy a bed in a town but not earn the money for it there (rpg-designer, 2026-12-13).
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- No refusal reads a faction label.
- A stranger is served, whatever its faction, for meals, beds, repairs, selling and work shifts.
- A person who attacked or stole there is refused, with a test for each service.
- The v1 disclosure N8 row is closed.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING (folded into this one; closes with it)
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261029-SHARED-ADMISSION-IGNORES-KEEPS-COIN-SO-A-NON-COIN-SUBJECT-IS-SENT-TO-A-SERVICE-THAT-REFUSES-IT

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
service admission

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Waits for a record per creature, which is memory step 2a; moved out of Milestone 1 (disclosure O1). Keep in mind: Look at it again after 2a.
None yet.

## Test Summary

## Files Changed

## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING: refuse a person with a held record or a visible mark such as a wanted notice and serve a stranger, with a test per service; close the v1 disclosure N8 row; update Bible and parity.
