---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Title
Creatures grow and fight in their own way: the first creature-building milestone

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
The owner approved the milestone page on 2026-12-28 (#1093 8142743587): "I approve the 15 changes, implemented one at a time, starting with hunger and collapse." This ticket holds the order, the finish line and the boundaries.

**Started (2026-12-28, #1093 8152485659):** the owner approved the one simulation plan, so the first change may start. The content of this milestone stays as approved.

## Scope
1. Hunger and collapse, three changes: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD; TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN; TCK-20261114-A-COLLAPSED-SLEEPER-WALKS-UNDER-A-LIVE-SLEEP-TASK.
2. 2a level-up points: TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO.
3. 2b skills into data: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA. 2c skills by nature and need: TCK-20261227-SKILLS-BY-NATURE-AND-NEED.
4. 3a memory clean-up: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR. 3b: TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER, then TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS. 3c: TCK-20261228-HOW-STRONG-A-CREATURE-SEEMED-IS-KEPT-ON-ITS-CARD.
5. The three small fight fixes before 4a, not counted in the 15: friends near the enemy count (TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO), own side alone is no reason to fight, ties. 4a (the careful step) is dropped: the free blow is removed instead, TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP (#1093 8178325408), before the walking clock; directly after the action record's first change the swing of a blow, TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (#1093 8178806107). The first area spell lands on its chosen place at the end of its cast time, on the action record (same decision); 4b TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS; 4c TCK-20261228-RUNNING-COSTS-BREATH; 4d TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE.
6. 5a TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND; 5b TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR. The scene of 5b carries the finish line.
7. Right after the milestone, as its own change: TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO.
8. What an attribute gives (the owner's page of 2026-12-29, #1093 8171585807), before 2a merges (#1093 8170315719): TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS; TCK-20261229-WHAT-AN-ATTRIBUTE-POINT-GIVES-IS-ONE-DATA-TABLE; TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE; then 4c and 4d of point 5.
9. After 2a merges, one small change each: TCK-20261229-ENDURANCE-AND-AGILITY-TAKE-LEVEL-UP-POINTS first; TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES; TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS; TCK-20261229-INTELLIGENCE-AND-WISDOM-TAKE-POINTS-FROM-A-BODY-WITH-MAGIC last, after bodies judge a fight with magic in it. Charisma waits for a feature that uses it.
10. Beside the milestone: TCK-20261229-A-FINISHED-QUEST-IS-PAID-AT-THE-HALL.

## Out of Scope
Gear, bows, practice, ambitions, life paths, the levelling pace, one SimQ rebalance. "No broader scope expansion is needed."

## Acceptance Criteria
- In a normal world at least 10 in 100 same-kind pairs at one level (2 or more) are 10% or more apart in full health, all 24 runs of a batch together, in each of three batches on one commit with three different seed pairs (owner, #1093 8154846676; before that "three daily runs in a row", 8143554847). Daily runs repeat the same seeds and are skipped on unchanged code, so they cannot average out chance. It was 8 in 100 one day and 3 the next, by chance.
- Of five pairs of brothers grown to level 10 by the game's own rules, at least three pairs are 10% apart in full health or in the strength of their blow. This is reported apart from the population number, never mixed with it.
- Results stand by kind.
- The brothers' fight scene records how they BEHAVE differently (skills used, steps back, running, whom they choose, when they leave), not only their numbers.
- The "before" is three batches on main right after part 1, with the seed pairs 42 43, 44 45 and 46 47; 2a does not merge until they are kept. The "after" is the same three on the commit with 5b. Worlds, limits, target and run count stay. No merge has to wait between the runs.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Scope only.

## Assumptions / Open Questions
- The population number is noisy: 13 of 165 pairs (8 in 100) in batch 52007441323, 10 of 397 (3 in 100) in the next, 52174106328; humans are 347 of the 397.
- The daily block: TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART (testing-planner). It shows no gap in blows: 60 to 70 in 100 pairs already differ there through gear, so strength of blow is read only in the brothers' scene.
Lower tickets that overlap a part are read when that part starts and join it or close.

## Durable state, lifecycle and clocks
N/A: scope only, no state.

## Problem
Creatures of one kind are copies of each other: usually about 3% apart in health at one level.

## Approach
One change at a time, one PR each. The calm pace ended on 2026-12-28 (#1093 8154517475); two changes may be built side by side when they edit different files (#1093 8154569084).  A daily run between the changes that move much: 1, 2a, 2c, 3b, 4b, 4c, 4d, 5a.

## Revert Path
Not applicable: scope only.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
