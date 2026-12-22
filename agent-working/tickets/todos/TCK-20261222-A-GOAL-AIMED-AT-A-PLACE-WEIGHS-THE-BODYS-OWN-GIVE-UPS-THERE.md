---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE
phase: open
date: 2026-12-22
tags: [cognition]
---

# TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE

## Title
A goal aimed at a place weighs the body's own give-ups there

## Status
BLOCKED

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
Found by the reading task of TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES. A body remembers that it gave up on a place, and that memory stops it from walking there again too soon. It does not lower the score of the goal that wants the place. So the goal can win again at the next decision, and lower goals are shut out while the body stands still. BLOCKED: the design is with rpg-designer, and it is a behaviour change, so the code also waits for a landing window.

## Scope
Not ruled yet. The proposal put to rpg-designer:
- One general rule for every goal aimed at a place, not a patch of the guild join.
- It reads only the subject's OWN record of the place (the navigation experience), never the world's map.
- It reuses the rule that already decides when a place is due for another try (`due_reason`, `src/strategy/experience_due.py`), so walk target and goal cannot disagree.

## Out of Scope
- The utilities of the guild join and the guild visit (their own ticket).
- How the walker goes around obstacles, and why particular tiles are given up on (TCK-20261121-TWO-ANCHOR-TILES-ARE-GIVEN-UP-ON-BY-MANY-SUBJECTS-FOR-THOUSANDS-OF-TICKS).

## Acceptance Criteria
- In a kernel scenario, a body whose guild hall is walled off gives up on it, and then takes another goal it can act on (a quest visit to a reachable town hall), while the record is not due.
- When the place becomes due again, the goal can win again.
- The same holds for one goal that is not a guild goal, by the same code path.
- A body with no give-up record scores exactly as before.
- Hunger, sleep and danger keep their present outcome when the only place that serves them was given up on, or rpg-designer has ruled otherwise.
- No scorer reads the world's true reachability.

## Related Tickets
- TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES (found there)
- TCK-20261117-A-SUBJECT-RE-CHOOSES-THE-TARGET-IT-JUST-GAVE-UP-ON (the give-up memory, divergence 2.220)
- TCK-20261123-A-SUBJECT-REMEMBERS-WHY-A-PLACE-FAILED-AND-RECONSIDERS-IT-BY-THAT-REASON (when a place is due again)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (a way-round give-up is remembered as a navigation experience)
- docs/guidelines/intentional_divergences.md (2.213, 2.220)
- docs/plans/systemic_world/experience_memory_design.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/strategy/destination_suppression.py, src/strategy/experience_due.py
- src/ai/goals/ (no scorer there reads a give-up record or an experience)
- src/systems/strategic_systems/intelligence.py, src/systems/strategic_systems/blocker_lifecycle.py (`giveup_project_end_update`)

## Assumptions / Open Questions
1. OPEN, with rpg-designer: does the remembered give-up fade with time, or hold until something changes? What the code does today for the WALK TARGET is a mix: an oscillation is due after 100 ticks, a block with bodies after 50, an occupied place after 10; a block by walls or terrain only is never due by time. Any record is also due once the body has moved more than 5 tiles from where it gave up, or when a severe need is served there (`data/content/strategy/navigation_experience_settings.yaml`, `next_review_tick_of`, `due_reason`).
2. OPEN: does the goal score 0 while the place is refused, or less than usual?
3. OPEN: if another building of the same kind stands, does the goal turn to it?
4. The record is kept per place AND purpose, and the purpose comes from the current project. A scorer runs before there is one, so the design must say which purpose it asks about.
5. A rule for all place goals moves many runs. It needs a full behaviour kit.

## Durable state, lifecycle and clocks
No new record is expected: the navigation experience exists, is hashed and is checkpointed. The review clock is the present one.

## Problem
`destination_suppressed` is asked before a walk target is written, not when a goal is scored. After repeated give-ups the project ends (`giveup_project_end_update`), and the next decision can choose the same goal, with a new project whose count starts at zero.

Seen by reading only. No run has shown it for a guild hall. In the shipped worlds a static check found no hall that cannot be reached: 10 worlds have eligible bodies, and over seeds 42 to 46 all 155 body and hall pairs, and all 155 body and town hall pairs, are connected and are walked by the real movement code with the body alone in the world. No open tile of any shipped world is cut off from its hall. The check does not cover other bodies in the way, or walls and buildings that appear during a run.

## Approach
Waits for the ruling.

## Revert Path
Revert the fix commit; no data migration is expected.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
