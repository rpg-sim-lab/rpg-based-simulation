---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-RUNNING-COSTS-BREATH
phase: inprogress
date: 2026-12-28
tags: []
---

# TCK-20261228-RUNNING-COSTS-BREATH

## Title
Running is faster and costs breath

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 100-250; layers 3

## Request Summary
Part 4c of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M3, rule 3. Owner: "Running should be evaluated for both pursuit and retreat."

## Scope
1. Walking costs what a body wins back. Running takes a fifth less time and costs 6 stamina a tile.
2. Below 10 stamina a body is out of breath: slow and without skills, until it is back at 30.
3. Today's 30% weaker blows of a tired body go in the SAME change, or tiredness is punished twice.
4. One exception by data: the wolf's trot costs no breath and is no faster.
5. Endurance opens to level-up points; stamina is 100 + 5 per endurance above 5.
6. When to run is weighed by the brain, in a chase and in a flight.
7. Out of breath is an event.

## Out of Scope
Charge, guard, bows.

## Acceptance Criteria
- For results by kind in the daily report, "out of breath" stands on the body row or the fight mark of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- PURSUIT: a hunter runs after its quarry; one of them runs out of breath and the chase ends.
- RETREAT: a hurt body runs from its enemy; one of them runs out of breath.
- The numbers of both stand apart in the PR body: tiles, stamina, who ran out, how it ended; with a control that only walks.
- The small plant eater gets away at first and is caught when out of breath.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (goes first)
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the walking clock of 4b; the stamina rules; src/engine/decision

## Assumptions / Open Questions
Between 4b and 4c a fast archer can back away without tiring; this ends it.

## Durable state, lifecycle and clocks
Out of breath has a start and an end line (10 and 30), so it needs a typed state or a derivation that remembers which side it came from: decide at the plan. Stamina must be in the state digest.

## Problem
Chases never end by tiredness, and a tired body only hits weaker.

## Approach
Use the clock of 4b with one factor; no second movement path.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Run 1 (state, penalty, largest stamina) is in. Two choices the plan did not state:
- A body being made is given its largest stamina from its own endurance, through a rule handed to the builder: the world builders may not import `progression` (layer contract), and neither a spawn table's classes nor a newborn give a class or breakthrough bonus. A recompute and a rebuilt survivor count both.
- Body states gained `is_out_of_breath` (a held state entered by stamina) beside `skills_barred`, for the vitals report.

Run 2 (gait, haste, the choice at each tile) is in. Choices the plan did not state:
- The old mode factors (1.2, 1.5, 0.5) were already gone with the walking clock; nothing was removed.
- The re-emission of a held move carries the stored haste, so a chase keeps it when the tracked position moves.
- "Moved lately" is the walking test over the window the danger reading uses for "closing".

Run 3 (review record, scenes, docs). Choices the plan did not state:
- The review record's `body` row is written once, when a body is first seen, so it cannot hold counts. `out_of_breath` is a per-body field of the key and tick rows instead: how often is the number of times it turns true, how long the ticks it stays true. The daily report does not sum it yet.
- The scenes build their bodies by hand. The hunter is hungry and has also chosen the fight, and each fleeing or hunted body has just been struck. The control patches the one function that says a body may run.

Decision 10 of the plan, settled at the design check of the finished code: the work queue keeps its own line of 20 stamina points, and the self estimate its share of 0.2. The queue's line decides who thinks first in a full tick, before a body is out of breath, so it does not mean the same thing. No reader of its own was found in the attribution code.

## Test Summary
The two scene files have not run yet; their tiles, stamina, who ran out and end for each side, with the control, are to be read from the scene output.

## Files Changed
None yet.

## Completion Summary
Not started.
