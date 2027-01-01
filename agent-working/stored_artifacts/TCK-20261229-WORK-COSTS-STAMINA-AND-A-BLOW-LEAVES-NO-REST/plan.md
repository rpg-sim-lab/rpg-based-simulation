---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
artifact_type: plan
date: 2027-01-01
tags: []
---

# Plan

Design: the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING. The blow part needs the swing branch merged.

## What changes in play
- Hard work takes breath. A full shift costs 40 of 100 stamina and a harvest 2 to 5, and none comes back during it. Few bodies are forced to rest by it; a body that worked a whole shift can run less far afterwards.
- A fight leaves no rest between blows, in the form chosen in design point 1. Only one form makes a long fight tire anybody.

## The shared core
One question in the stamina count of the tick: does this body get stamina back now? It has one home, beside the check for a priced action, and two reasons to say no: the running action has a price, or the body recovers from a blow. Work and blows use the same place. Combat and the work phase hold no rule of their own about the return.

## Values
- `stamina_per_tick` in the rows of harvest and heavy work; 0.2 is the first value from the owner's page.
- In the blow settings: whether stamina returns during the recovery from a blow, as a named choice and not a formula.
- The load stops when a body with the smallest pool could never pay price x length of a row, or when a price is above 0 but so small that the update compactor may drop it. The message names the file, the row and both numbers.
- No new saved field. If one is needed, stop and ask the planner.

## Steps (each fits one worker run)
1. **Work has a price.** The values in the rows; the two load checks, also for the longest thing that a `from_target` row may work; the old control that expects stamina to return during priced work, restated on a row without a price. Chapter 01: the real prices, and the two unused constants with their unused functions removed. About 10 files.
2. **No rest after a blow.** The one condition and its value; chapter 02; the divergence note. About 8 files.
3. **Scenes.** The scenes of the test plan; each effect seen alone with the other switched off in the test's own data; the daily worlds come after the merge. About 6 files.

Step 1 does not need the swing except for the merge of the schema file. Step 2 does.

## What moves
- Stamina of working and fighting bodies, so every world hash moves, and some simulation-quality anchors may. Measure a sample before the PR is called ready.
- The recover goal will start more often. More rest means a little less harvest and fewer shifts.
- With the strongest form of step 2: out of breath after about 19 blows from a full pool, then no skills, no running and no graze. Long fights, many-against-one fights and boss fights shift most. The survival numbers of each kind go in the PR body.
- The catalog fingerprint moves.

## Hazards
- A body below the price of a whole shift is refused at the start. A poor and tired body must rest first and not ask for ever. The scene for it: it rests, then works, then eats.
- "The bar is not full" is also true after eating, changing gear or a failed act, and for a newborn. Used alone it would stop the return for bodies that never struck.
- A body in HOLD gets four times the return. A fighter that holds its place between blows would cover the cost at once if the condition did not come before the rate.
- A shift keeps the bar standing. A body that goes from a fight to work with a half-full bar must not lose its return for the whole shift and after it.
- The compactor can drop a very small price.
- The strike bundle changes blow speed. The count of blows to breathless moves with it: compute it again after that merge.

## Not here
The price of running and of a blow; what a tired body does; collapse; what wakes a working body (a lack of stamina does not).

## Answers (rpg-designer, 2027-01-01)
1. "Recovers from a blow" is the whole time between two blows.
2. "The bar is not full" is the whole condition: no test for a foe, no saved field. It stands before the rate.
3. Skills and area blows count by themselves, they empty the same bar.
4. Heavy harvest and the paid shift cost 0.2. Light harvest, picking up, looting and repair cost 0; craft 0.2 when it comes.
5. A body below the price of a whole shift is refused, as now. No part shift.
6. The return of 2 and 8 a tick moves to content in this change.

## Order (rpg-planner, 2027-01-01)
This ticket goes before repair and craft, right after the swing. It needs no row of theirs.
