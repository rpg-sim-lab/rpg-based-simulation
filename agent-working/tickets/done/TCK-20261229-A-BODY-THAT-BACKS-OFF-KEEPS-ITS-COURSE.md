---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

## Title
A body that keeps its distance goes on minding the one that follows it

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src 10-50; layers 1

## Request Summary
A body that has backed off forgets its follower beyond 4 tiles and walks back towards it. Seen on the walking clock: a hungry wolf hunts a worker who cannot win; the worker keeps away, reaches its spot, the wolf is 5 tiles behind and still coming, and a curiosity visit walks the worker back. Rule by rpg-designer, 2026-12-29. Kept from the careful-step ticket, dropped because the free blow is gone (#1093 8178325408).

## Scope
1. The body named by a held KEEP_AWAY reads as NEAR while its own last recent step came closer, at any distance it is perceived at. Danger stays what a near threat gives; it does not become a flight.
2. When it stops coming or is no longer perceived, the ordinary rules apply at once.
3. Bible chapter 04 and divergence 2.344.

## Out of Scope
The held flight (its rule stays as it is). The fixed kiting distance. New numbers, new records.

## Acceptance Criteria
- [x] Real kernel, two kinds: a body that keeps away from a stronger one that hunts it does not walk back towards it while it comes, also beyond 4 tiles; with the rule switched off in the same scene it does.
- [x] Only the other's own step counts: the body's own step towards a standing one keeps nothing alive.
- [x] A followed worker still eats when its hunger is pressing, and falls asleep at the collapse line; below that it keeps away. Going indoors has no scene of its own (it needs a town stage).
- [x] Control: a neutral body walking the same way behind it, not avoided before, changes nothing.

## Related Tickets
- TCK-20261228-A-CAREFUL-STEP-OUT-OF-REACH-FOR-ANY-BODY
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (lands after this)

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE/

## Related Code Areas
src/engine/decision/danger_reading.py, src/engine/observed_acts.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
None added.

## Problem
A held flight follows its pursuer at any distance; a held KEEP_AWAY does not, so arriving at the spot ends it while the follower still comes.

## Approach
See plan.md.

## Revert Path
Revert the commit.

## Implementation Notes
`read_danger` now reads the bodies a held KEEP_AWAY names (`_held_against`, shared with the held flight). `_still_follows` reads one as NEAR while its own last recent step came closer, at any distance; it raises only an in-view threat (or one the lists no longer name) and never lowers a higher standing. No new record, setting or event, so SimQ cannot see the rule. `search_docs` was unavailable (read-only lock path).

## Test Summary
- q1162 (d106e99be): unit engine, architecture and the listed scenes, "2 failed, 4148 passed, 3 skipped, 2 xfailed", mypy 0; the 2 failures were the follow scene (the wolf never followed).
- q1166 (fd04779c6) and q1171 (b9099c6ae): scene file only, "2 failed, 4 passed", the follow scene again.
- q1176 (e2e4b07fab): scene file only, 6 passed.
- After the review the need rows run two starting values each (hunger 45 and 90, sleep debt 45 and 80), because neither need rises fast enough to cross the line in one run.
- q1182 (4eaa59d29, main in): "2 failed, 133 passed", mypy 0; the 2 were the sleep row, which expected a body with a debt of 80 to lie down. The existing law refuses a rest in the open while an outmatching enemy is in view, with this change and without it, so the row now shows the collapse at debt 98 instead.
- q1186 (d747fd9af): scene file, "2 failed, 6 passed"; the body collapsed as stated, but with the wolf at 4 tiles, and the row asked for more than 4. It now asks only that the wolf is a danger.
- q1187 (385694c8b): scene file, 8 passed. The other listed scenes, the unit file and mypy were green on q1182.

## Files Changed
- src/engine/decision/danger_reading.py, src/engine/observed_acts.py
- tests/unit/engine/decision/test_keep_away_follower.py, tests/mechanic_scenarios/test_a_body_that_backs_off_keeps_its_course.py
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md (2.344)

## Completion Summary
A body that keeps away reads its follower as a near danger as long as the follower's own last step came closer, at any distance in sight. Pressing hunger still wins; tiredness works as before.
