---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED

## Title
A body that agrees to help does not go to the one who asked

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 8; src 51-150; layers 2

## Request Summary
Found by rpg-designer on 2026-12-25 while reading q640 (source read) and CONFIRMED the same day by q647 (seed 44: 101 agreements, no helper walks to the asker). In q640's seed 44, 103 offers of help produced no band.
- An offer may go to anybody within 15 tiles, or to a trusted body at any distance, and is accepted as soon as the other body is asked.
- A band forms only while the two stand within 10 tiles.
- The accepted agreement is stored only on the asker. The code that makes a member follow its leader looks for it on the member, so the helper agreed and does not know it.
- An accepted offer no longer counts as pending, so the asker asks again.

## Scope
1. CONFIRM FIRST: for each accepted offer in seed 44, with and without #1365, print the distance at acceptance and the smallest distance while the agreement lives. Mostly 10 or more with the change confirms the cause; rows that come within 10 and form no band go to rpg-designer.
2. If confirmed, rpg-designer's ruling:
   - An accepted offer is held by both sides, as the same agreement.
   - The helper gets a scored goal to go to the asker. It ends when they meet, the agreement ends or the asker dies. A pressing need or a present danger wins over it.
   - The band forms when they meet, at the existing 10 tiles; that distance is not widened.
   - While an accepted agreement between the two is live, no new offer goes to the same body.

## Out of Scope
- Bands for a shared purpose (hunt, journey, guarding): rpg-designer's own design.
- The other help needs and their thresholds.

## Acceptance Criteria
- [ ] The confirming counts are in investigation.md with run, seed and commit.
- [ ] Real kernel, at least two kinds that can ask for help: an asker with a need and a helper 13 tiles away end up in a band after the helper walks there; without the need no band forms (control).
- [ ] The pair holds one accepted agreement, not many.
- [ ] A starving helper eats first.
- [ ] The asker dies on the way and the helper drops the goal.

## Related Tickets
- TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE (scope point 2, last line, answers it; close it with this one)
- TCK-20261225-THE-GUIDE-NEED-ASKS-WHERE-THE-BODY-STANDS-NOT-WHETHER-IT-KNOWS-THE-TARGETS-LAND
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Related Docs
- docs/simulation/domains/cooperation_contract.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/domains/cooperation/

## Assumptions / Open Questions
- It adds a goal, so it needs a design-fit check at plan stage. It comes after scored brain PR 2.

## Durable state, lifecycle and clocks
The helper's copy of the agreement is durable: created at acceptance, ended together with the asker's copy. Both ends must close on death, expiry and completion.

## Problem
A person who agrees to help stays where it is, so a wounded person's call for help brings nobody.

**Confirmed on seed 44, ticks 0 to 270 (rpg-implementer, host run q647):**

| | without the walk to the town centre (#1365) | main before #1365 |
|---|---|---|
| agreements to help | 101, only two pairs repeated | 22, over 12 pairs |
| still 10 tiles or more apart at their closest | 101 | 6 |
| groups formed | 0 | 7 |

In all 101 neither body moves. On main the walk to the town centre brought some of them together by chance.

## Approach
Store the agreement on both sides and give the helper a scored goal to walk to the asker.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
2026-12-25: rpg-implementer-ubuntu writes the plan. Two PRs: A, the agreement held by both sides and no repeated offer (records only, no goal code); B, the scored goal, after scored brain PR 2, with its tunable numbers in data. Design-fit review before code.

## Test Summary

## Files Changed

## Completion Summary
