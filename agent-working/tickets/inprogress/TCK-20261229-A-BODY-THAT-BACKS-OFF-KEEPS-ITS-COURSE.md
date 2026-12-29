---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

## Title
A body that keeps its distance goes on minding the one that follows it

## Status
INPROGRESS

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
- [ ] Real kernel, two kinds: a body that keeps away from a stronger one that hunts it does not walk back towards it while it comes, also beyond 4 tiles; with the rule switched off in the same scene it does.
- [ ] Only the other's own step counts: the body's own step towards a standing one keeps nothing alive.
- [ ] A worker followed for a long time still goes to eat, or indoors, when the need is pressing.
- [ ] Control: a neutral body walking the same way behind it, not avoided before, changes nothing.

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
NOT green: the main scene fails. Three check rounds used.
- q1162 (d106e99be): unit engine, architecture and the listed scenes, "2 failed, 4148 passed, 3 skipped, 2 xfailed", mypy 0; the 2 failures were this scene (the wolf never followed).
- q1166 (fd04779c6) and q1171 (b9099c6ae): new scene file only, "2 failed, 4 passed". The follow scene (human, dwarf) still fails: the body steps west, towards the coming wolf, in ticks 3 to 5 with the rule on. The rule-off arm was never reached. The hunger and neutral scenes pass.
- Untested hypothesis (source read only): the errand's walk starts before the body's first brain turn, so no comparison has yet run when it steps back.

## Files Changed
- src/engine/decision/danger_reading.py, src/engine/observed_acts.py
- tests/unit/engine/decision/test_keep_away_follower.py, tests/mechanic_scenarios/test_a_body_that_backs_off_keeps_its_course.py
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md (2.344)

## Completion Summary
