---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME
artifact_type: plan
date: 2027-01-01
tags: []
---

# Plan

Design: the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING. Starts after the swing branch is merged; both change the same files. The stamina ticket follows this one.

## What changes in play
A body that crafts or repairs stands at it for a number of ticks. Goods, coin and the finished thing change hands at the end. A hard hit or a changed mind stops it, and the body keeps its materials, coin and kit.
No body in a shipped world does either today (investigation), so a daily world stays the same until a goal asks for them. See design point 1.

## The shared core
One new sort, `make`: at the end something is made or mended from what the body has with it. Craft and repair are two rows of it. The code knows the sort; it knows no recipe, building kind or role.

- A request names its row and its `what` (a recipe, or the gear to mend). The row gives the sort; the target no longer does.
- "The same request" means the same row, target and `what`. A changed `what` is another choice and stops the work.
- An end may carry transfers and a change of gear, both through the apply path that exists.
- The same check runs at the start and at the end: materials, coin, room in the bag, the place. What fails at the end stops the work and takes nothing.
- No new saved field. If one is needed, stop and ask the planner.

## Values (content rows, no formulas)
- `action_rows.yaml`: a row `craft` and a row `repair`, with ticks, attribute, bar, hit limits and `when_stopped: lost`. Stamina price 0 here.
- `recipes.yaml`: an optional `ticks` of a recipe; left out means the number of the row `craft`.
- The repair price for each missing point, the durability it restores and the thing used up away from a smith are code constants today. They become values of one content record, with today's numbers.
- A wrong name or number stops the load and names the file and the row: an unknown attribute, ticks below 1, an unknown item.

## Steps (each fits one worker run)
1. **Core.** The sort `make` in the schema; the request with row and `what`; the sort chosen by the row; the wider "same request"; an end that can change gear. Harvest, looting and shifts behave as before. About 10 files: action schema, actions, busy, body action phase, action rows, their unit tests.
2. **Craft.** `REQUEST_CRAFT` becomes a request for the row `craft`. Its effect moves to the end of the work, through the same CRAFTING transfer and events. Recipe ticks with their load check. Old tests that expect a craft in one tick are restated: they wait for the end. About 12 files.
3. **Repair.** REPAIR becomes a request for the row `repair`. Smith or kit is settled at the end. It no longer needs or empties the bar. Price numbers move to content. About 12 files.
4. **Scenes and laws.** The scenes of the test plan; Bible chapter 03 (today it says "in the same tick"); the divergence note; ME-S24 gets "at the end". About 8 files.

Steps 2 and 3 do not depend on each other. If point 1 says "repair only", step 2 waits for the recipe ticket.

## What moves
- Tests that read a craft or repair after one tick.
- The catalog fingerprint (new rows), so the run identity moves. Old checkpoints still load: the record has no new field.
- No daily-world number should move. If one does, a hidden caller exists: stop and report.

## Hazards
- The adventure planner sends `REQUEST_CRAFT` each time it decides. The request must be recognised as the running one, or the work starts again for ever.
- At a smith, the same target can mean a shift, a craft or a repair. A test holds the three apart.
- The smith closes, or the body is pushed out of reach: the end check must see it, as it does for a shift.
- Coin is spent during the work (a fee, a theft): refused at the end, never below 0.
- The worn thing is swapped or breaks during the repair: mend what is worn at the end, and charge for that.
- The CRAFTING transfer carries the price in two fields, and repair was once charged twice. Test the exact purse.
- Gear work and "the weapon breaks during a swing" (strike bundle) read the same durability. Whoever merges second reruns the other's scene.

## Not here
New recipes, quality by skill, learning a recipe, a goal to craft, the dead blacksmith phase, armour that an ordinary blow does not wear.

## Needs an answer (owner or designer)
1. **Build it now?** No body does either. Options: (a) core and repair now, with a small goal "mend my gear", since role gear now wears out; (b) core only, with craft waiting for the recipe ticket; (c) all as written, unused until later; (d) wait.
2. **Lengths.** How many ticks is a craft and a repair? One length, or longer for a harder recipe or more damage?
3. **Which attribute shortens them?** None, strength, intelligence, or a different one for each.
4. **Where may a body craft?** Anywhere (today), or only at a building whose service lists the recipe?
5. **Who gets the coin of a craft?** Today nobody is named. The building's purse would match repair.
6. **Who works at a smith's repair?** The customer stands there for the whole time, or leaves the thing and returns.
7. **Kit repair.** Anywhere as today? The same length as at the smith?
8. **One thing or all worn gear** in one repair?
