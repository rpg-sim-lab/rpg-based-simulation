---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING

## Title
The region stabilization goal walks bodies into the danger, changes nothing there and never ends: it is retired

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 12; src medium; layers 2

## Request Summary
Found by rpg-implementer-ubuntu-3 on 2026-12-25 while tracing the land deaths in highland_traverse (4 of 6 deaths, seed 42, 2,400 ticks). RULED by rpg-designer the same day: retire the goal for every body; a goal with a cause is a later design of its own, after M1.
Why (read in the code, not run): the score is only the region's danger, and most authored wild regions give the full score. The target is the region's centre. No action lowers a region's danger and nothing reads the project to change the land. The goal has no completion check. It asks nothing about the body, so wolves and goblins hold it too.

The owner approved the removal for every body on 2026-12-25 (#1093 8052869172), knowing that goblins, orcs and wolves on hazardous land will roam and fight more.

Evidence (main, seed 42; each body held a stabilize project aimed at (100, 100), the centre of the pass; the goal score was not recorded):

| Body | First held | Health and place then | Ticks held | Died |
|---|---|---|---|---|
| 15 | 66 | 117, (117, 91) | 123 | 557 |
| 18 | 963 | 87, (116, 106) | 381 | 1444 |
| 9 | 972 | 97, (116, 110) | 399 | 1633 |
| 12 | 969 | 96, (116, 116) | 122 | 1822 |

## Scope
1. Remove the scorer, its registration, its branch in the strategic pass, its activity settings row, and the regional danger helpers that then have no production caller (check first). Remove the goal and project kinds if nothing else uses them. DirectiveKind.STABILIZE and the trauma concern stay: they are separate things.
2. A saved "stabilize" project must not hold a body for ever: the plan says how an old save loads.
3. Mechanics chapter 04, section 2a and every other place in the chapter that lists the scorer: two lines, no such goal today and what a future one needs (a cause the body knows of as its target, and an end when the cause is gone or the body gives up). Correct the need-pull comment that lists its 100.
4. The hungry hunter ticket below is checked again afterwards: this goal was its unrelated project.

## Out of Scope
- A "leave this region" goal, or anything else that replaces the goal.
- A region that bodies can make safer (rpg-designer, after M1).
- The parity row and the divergence note: at the milestone.

## Acceptance Criteria
1. No body gets a stabilize goal or project, and no production code names one, apart from loading an old save.
2. An old save with a stabilize project loads, and its body chooses another goal.
3. One real-kernel scenario with default flags, two differing kinds: a townsperson with ordinary business in a land hazard above 1.0, and a goblin at the edge of its hazardous camp. Neither walks to the region's centre for this goal. The scenario also states what each body does instead. The control is the same scene before the change, which shows the walk.
4. The PR body and the merge ask disclose: goblins, orcs and wolves on hazardous home land are no longer pulled to its centre and held there, so they act and roam more, and meetings and fights may shift. They do not claim that the land deaths stop. People killed by goblins, orcs and wolves go on the watch list for the next daily batch.

## Related Tickets
- TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND (ubuntu)
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
- TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/ai/goals/region_stabilization_scorer.py; src/ai/goals/__init__.py; src/systems/strategic_systems/intelligence.py; src/systems/world_systems/events.py; src/core/strategic.py

## Assumptions / Open Questions
- Natives that drift away from home for good after this are a finding for rpg-designer, not a reason to add a goal that holds them.

## Durable state, lifecycle and clocks
Removes a project kind that can be in saved worlds; see scope item 2.

## Problem
A goal that claims to make a region safer only moves bodies to its most dangerous part and keeps them there.

## Approach
Retire the goal and everything only it uses; handle old saves; prove it with a real-kernel scenario.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
