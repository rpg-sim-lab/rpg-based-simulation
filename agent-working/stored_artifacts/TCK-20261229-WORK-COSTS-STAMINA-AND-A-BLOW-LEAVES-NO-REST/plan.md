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

Design: the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING. Comes after TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME, so that the new rows are priced once. The blow part needs the swing branch merged.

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
3. **Scenes and the daily world.** The scenes of the test plan; one daily world before and after step 1, and again after step 2, so that each effect is seen alone. About 6 files.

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

## Needs an answer (owner or designer)
1. **What is "recovers from a blow"?** (a) the swing only; (b) the half after the swing; (c) the whole time between two blows. With (a) or (b) a fight still never tires a body at today's numbers. With (c) a body is out of breath after about 19 blows.
2. **How do we know it without a saved field?** For (b) and (c), "the bar is not full" catches other acts too. Accept that, accept it only while the body has a foe, or allow one saved field.
3. **Do skills and area blows count** like a plain blow?
4. **Which rows are heavy work?** Heavy harvest and the paid shift are named in the ticket. Light harvest, picking up, looting, craft and repair are open.
5. **Is 0.2 right for a 200-tick shift?** It costs 40, and a body below 40 may not begin. The same 0.2 for a harvest is hardly felt.
6. **May a tired body begin a shift and stop when it has no breath,** with part pay, or is it refused as the code does now?
7. **Stamina return (2 and 8 a tick) stands in code.** Move it to content here, or in its own ticket?
