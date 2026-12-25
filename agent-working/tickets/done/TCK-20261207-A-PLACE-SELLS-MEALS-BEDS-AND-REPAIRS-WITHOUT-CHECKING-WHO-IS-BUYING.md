---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING

## Title
A town place sells meals, beds and repairs without checking the buyer's relationship, so a hostile warlord eats at its enemies' inn

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
**Folded into TCK-20261109-M1-WHO-A-PLACE-REFUSES on 2026-12-13** (rpg-designer's suggestion, rpg-planner's decision). Do the work there; this ticket closes with it.

Decision 68, option a. lead-planner-u24's review of FLW s42 (brief §2) found a hostile goblin warlord buying meals at the town inn. Building service checks the species (coin-keeping, trading), not the relationship. This is v1 disclosure N8 (raider 27, crowded s45). The D68 ruling promised a later ticket; none was filed, so this is it.

**BLOCKED:** roadmap §12.5 holds "who a place refuses (decision 68)" on per-subject records (owner, 2026-10-23, #715 6356123802). Fix timing is the owner's.

Authority: owner answers #1045 7471392508 to the cognition brief 7471390157 (brief file /mnt/data2/rpg-measure/lead-u24/cognition/cognition_next_stage_brief.md, sha256 a27765b7...d33b), the widening 7471418804, and the filing plan 7471420001 + addendum 7471428948, OK'd by lead-planner-u24 at 7471427457. Filed by rpg-planner on 2026-12-07.

## Scope
Once per-subject records exist:
1. The place refuses a buyer on a record it holds against that person or a visible mark such as a wanted notice, never a faction label. Strangers are served (decision 68).
2. This covers meals, beds and repairs, through the one shared admission path.

## Out of Scope
- Faction-label checks.
- Anything before per-subject records land.

## Acceptance Criteria
- A person with a held record or a visible mark such as a wanted notice is refused, and a stranger is served, with a test for each service.
- The v1 disclosure N8 row is closed.
- Bible and parity are updated.

## Related Tickets
- TCK-20261029-SHARED-ADMISSION-IGNORES-KEEPS-COIN-SO-A-NON-COIN-SUBJECT-IS-SENT-TO-A-SERVICE-THAT-REFUSES-IT
- TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN (done)

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.3 item 1 and §12.5
- docs/plans/systemic_world/v1_disclosure.md N8
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/domains/*/building_services.py (shared admission)

## Assumptions / Open Questions
- Blocked as stated. Host: every run, including a read-only script that imports src, needs an S9 recorded by lead-planner-u24 first and rpg-planner's HOST GO. Only one heavy job runs at a time, RPG first, and no pytest runs during a measurement run. Every push needs an S10. Part A is scheduled behind M1 item 4 (owner answer 1).

## Durable state, lifecycle and clocks
Reads per-subject relationship records (not yet existing).

## Problem
Hostiles use their enemies' town services.

## Approach
Wait for per-subject records, then gate admission on the held record or the visible mark.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DUPLICATE

## Disposition Rationale
Merged into TCK-20261109-M1-WHO-A-PLACE-REFUSES, which carries what is left: refuse a person with a held record or a visible mark such as a wanted notice and serve a stranger, with a test per service; close the v1 disclosure N8 row; update Bible and parity. Evidence for the merge: Its own text says it was folded into the who-a-place-refuses ticket and closes with it. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-A-PLACE-SELLS-MEALS-BEDS-AND-REPAIRS-WITHOUT-CHECKING-WHO-IS-BUYING: merge into TCK-20261109-M1-WHO-A-PLACE-REFUSES
```
