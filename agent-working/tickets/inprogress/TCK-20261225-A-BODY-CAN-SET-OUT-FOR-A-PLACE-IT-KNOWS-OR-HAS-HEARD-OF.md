---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
phase: inprogress
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Title
A body can set out for a place it knows or has heard of

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 11; src M; layers 2

## Request Summary
Slice 4, second PR: no goal takes a body to a place just to be there. Seeing the world, finding new land and reaching prey out of sight all need this one step. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. One step with a target from the body's own memory or leads, never the true map.
2. It ends on arrival, when the way is closed, or when the place is seen gone.
3. The same step serves every kind; who uses it is data.

Added by rpg-planner, 2026-12-26 (owner #1093 8086210617: actions before ambitions). This is the shared errand step every new way uses, so it comes first:
4. Shape: walk to a place the body knows, do one act there (the act is named by the goal), end with a typed result (done, refused, gone, way closed), then leave that target alone for a day (number in data). The walk of the own-land rounds is the pattern; own land moves onto this step if that is a small change, else the plan says why not.
5. The first user is in this ticket: a curiosity scorer (drive x how little is new nearby) with the option "visit": a known place it has not been to, or not for some days; nearer and less feared is better; a short look around refreshes what it knows. Searching and asking for news are later options of the same scorer.
6. A brief design review of the plan before code; the later ways do not repeat it.

## Out of Scope
Plans and ambitions (slices 5 and 6). Learning places from others (C4). Searching for an unknown building.

## Acceptance Criteria
- Real kernel, two kinds: a body that knows a far place and is asked for it by a goal arrives; a body that does not know it never sets out; a remembered place that is gone ends the step.
- A second, different case is added by a data row only, with no code change.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF/

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
It lands with or just before own land, its first real user; then the default aim of slice 5, later the walk to a body that asked for help.

## Durable state, lifecycle and clocks
One new optional field, `ObjectiveState.errand_act` (which act the walk is for); it lives and ends with its project record. The place record exists. The day's rest is read from ended project records.

## Problem
Aims beyond the body's sight have no act that serves them.

## Approach
It is a step, not a wish: it has no score of its own, ever (rpg-designer, 2026-12-25). The goal or plan that asks for it brings the bid. It reads places through the existing reader.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
