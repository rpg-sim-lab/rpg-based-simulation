---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING

## Title
One record of what a body is doing, and one data row per action

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 45; src 400-800; layers 4

## Request Summary
A body at work has one small record: what it does, with what, since when, until when. One data row per action holds its length and rules, and the effect comes at the end. Harvest, picking up, looting and paid work move onto it. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764, a busy body gives no free blow 8174020923.

## Scope
1. Rows, their check at load, the record, its typed update, saving, and the one question "is this body busy, and until when".
2. Harvest: one place that stops, ends and starts actions, after walks and blows; who acts and who walks ask the record.
3. Picking up and looting by request; the old harvest part is removed.
4. Paid work, pay for the part done, and who comes first at one tree.
5. What wakes a busy body (one line of data per event), the head start of going on, no free blow by a busy body, the scenes and the documents.

## Out of Scope
Eating, gear, potions, trade, quests, lessons, craft, repair, stamina for work: a small PR per group afterwards. Any use of "others can see that a body is busy".

## Acceptance Criteria
- The proofs named in the plan ("Proof of the first change") hold in the real kernel, two kinds or more, each with a control.
- An enemy that steps away from a body in the middle of an action takes no free blow from it; the same step away from an idle body does. Walking, fighting and standing are not "busy".
- The owner's condition: every field of a row changed in data only, and one row added with an existing sort, are followed by the game with no code change.
- The saved form changes once, with the next free number, and nothing else changes it in this PR; an old save in the middle of a harvest or shift loads with an idle body.
- No second answer to "busy" is left: the seven places that read the task today ask the record.
- The event of a stopped action is recorded; the PR body has the Watch / Wrong if, SimQ coverage and design-fit lines.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR (first: the rule for removed saved fields)
- TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE (first)
- TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE (its walk-over looting ends here; the goal to loot stays there)
- TCK-20261123-A-SECOND-WORKER-STARTS-A-MAINTENANCE-SHIFT-ANOTHER-ALREADY-HOLDS-AND-LOSES-IT-UNPAID

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/03_economic_laws.md; docs/mechanics/04_strategic_cognition.md; docs/engine/authoritative_pipeline.md

## Related Stored Artifacts
plan.md, reviewed twice for its design (FIT, FIT, FIT_WITH_NOTES with the note taken in)

## Related Code Areas
src/engine/pipeline_phases/; src/core/; src/content/; src/engine/legality.py

## Assumptions / Open Questions
Until the loot ticket is built a body picks up only by the request step 3 makes; the plan's wording rules.

Which text is final: `plan.md`, sha256 358756cd3504. It is draft 3074b645 with the owner's two answers in section 8. The owner's comments name 361b4a24, the draft minutes before; after it one point changed: a hit in the last tick of a shift, if large enough to stop the action, pays the part done (5 of 6 coins) instead of nothing. The two choices he answered read the same in both.
 Read every caller of the free blow before step 5.

## Durable state, lifecycle and clocks
The record on the body: written when an action starts, cleared when it ends or stops, saved and part of the state hash. Its clock is the last working tick, fixed at the start.

## Problem
Being busy is told in seven places by the task, paid work hides its start in the task, looting has no task, and most actions take no time at all.

## Approach
The plan, in five worker steps on one branch, one PR.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
