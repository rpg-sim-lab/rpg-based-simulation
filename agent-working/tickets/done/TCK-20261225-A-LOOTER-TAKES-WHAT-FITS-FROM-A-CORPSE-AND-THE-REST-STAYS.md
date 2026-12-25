---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS

## Title
A looter takes what fits from a corpse and the rest stays on it

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 5 src; src M; layers 3

## Request Summary
rpg-planner ruling, 2026-12-25: a looter takes what fits from a corpse and the rest stays on it. Its own small PR before kill loot.
The approved draft #715 7097645868 says "the take rule is unchanged"; this changes it, because one bone that does not fit would make a body leave its meal. The merge ask says so. If the owner says no, this ticket is dropped and kill loot keeps its old section 4.

## Scope
1. By unit: taken = offered minus what `place_stacks` leaves over. Heir and looter use one function.
2. A corpse can be taken when at least one unit fits or it has coin; else no channel, and it does not hide the next one.
3. The taboo's refused meat is removed before fitting.
4. Order: food this body may eat (its diet and taboos) first; other meat ranks with goods; then one fixed declared order, ties by item id. An unknown item id still raises its rejection event and does not block the rest.
5. Corpse plus bag are equal before and after. One transfer: what the looter gains, coin included, leaves the corpse in the same update.
6. What is left keeps the corpse's clock, is open to the next looter and leaves by today's decay record.
7. A body that can take nothing is not offered the corpse again until its room or what lies there changes: read from `can_take` each time, nothing stored.

## Out of Scope
Chests and ground items keep their rule. No prices, bag sizes or new items.

## Acceptance Criteria
1. A nearly full bag takes the units that fit and the coin; the rest stays on the corpse.
2. A corpse with a remainder nobody can fit causes no repeated channels and does not hide another corpse.
3. Corpse before = taken + left, with two stacks of one item and a part-taken stack.
4. Real-kernel scenario with two kinds of looter; control: main's rule gives the same body nothing.
5. Tests: room for part of a stack; no room at all; two looters on one tick; with room for everything the result equals today's.
6. The PR body puts the #715 7097645868 line beside the new rule, one sentence each.

## Related Tickets
- TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE (follows this)
- TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH (the fitting function; lands first)
- TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE (`can_take`; lands first)

overlap scan: 1 hits, none duplicate (TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION is process work, unrelated to looting)

## Related Docs
docs/mechanics/03_economic_laws.md (3.2, Looting)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS/

## Related Code Areas
src/engine/interaction.py, src/engine/carcass.py, src/core/conservation.py, src/core/inventory.py, src/ai/goals/food_observation.py

## Assumptions / Open Questions
None open.
Accepted limit (rpg-planner-ubuntu, 2026-12-25): a corpse holding only items with unknown ids, without coin, is skipped by the picker, so no channel starts and no event is raised, as for ground items since #1347. The load-time check is codebase-implementer's P3 ticket.

## Durable state, lifecycle and clocks
No new state. A corpse's stacks can be left part-taken; it keeps its decay tick.

## Problem
A corpse loot is all or nothing: a body whose bag cannot hold everything takes nothing, its meat and coin included.

## Approach
The offer from a corpse is the part that fits, by unit; the transfer debits the corpse by exactly that.

## Revert Path
Revert the commit.

## Implementation Notes
- Cause-record loot rows: a second looter is now accepted, so each row credits what that looter's bag gained out of what left the body, counted down per body; the rows of one body never add up to more than left it.
- Accepted: a looter that dies on the tick it loots shows no food in its loot row, its bag being empty by then.
- Not fixed here, left to the decay-tick change (it rewrites the same function): the run ledger books the whole tick-start meat of a body a loot emptied as looted, even a unit an eater took first on that tick. The total still balances.
- `what_fits` moved to `core/inventory.py`; `corpse_offer` in `engine/carcass.py`; the resolver takes the smallest of what the body holds by then, what was asked and what fits.
- Two takers on one tick share a body: the resolver reads the body as earlier transfers left it, and an emptying take drops the part-left copy so the apply step cannot put it back. A body taken whole stays locked.
- #1347's tile-offer rows gave their corpse 3 coin by default; where they mean "nothing to take" they now say `gold=0`, and one row covers the coin case.

## Test Summary
- Kernel scenario `tests/mechanic_scenarios/test_a_looter_takes_what_fits.py`: a human and a wolf, control all-or-nothing, no channel on the rest for 50 ticks.
- Unit `tests/unit/resource/test_a_looter_takes_what_fits.py`.
- On the branch merged with main b94a7cf0b: unit engine, resource, observability, world, ai, core, architecture, mechanic scenarios: 7191 passed; 19 failed or errored ids rerun alone, 16 passed and 3 skipped (paired tests). The run used `-p no:logging`, which removes `caplog`. `tests/tools`: 8762 passed.
- `codebase.health check`: OK.

## Files Changed
src/core/{conservation,inventory}.py; src/engine/{carcass,economy,interaction}.py; src/ai/goals/food_observation.py; docs ch03 3.2 and known_limitations; the two new test files; two older test files.

## Completion Summary
A looter takes the units that fit its bag and the coin, and the rest stays on the corpse with its clock. Divergence rows are named in the PR body, not edited.
