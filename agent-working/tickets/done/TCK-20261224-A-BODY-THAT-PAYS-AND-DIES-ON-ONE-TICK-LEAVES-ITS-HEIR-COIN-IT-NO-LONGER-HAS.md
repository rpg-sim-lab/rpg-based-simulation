---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS

## Title
A body that pays for something and dies on the same tick leaves its heir coin it no longer has

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P0

## Route
R3

## Estimate
files 5; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END and run again by rpg-implementer-ubuntu-3. It breaks the conservation of coin (EXCH-02).

Through the real refine and apply, on a built state: a body with 10 gold buys a meal for 5 at an inn and dies of old age on that tick. The inn gets 5 and the heir gets 10, so the world gains 5. Without the meal the world gains nothing.

How often it happens in a real run is not known. Two short runs (400 and 200 ticks) had no leaking tick.

## Scope
1. The estate is what the body still holds after everything it paid and received on that tick, coin and goods.
2. The same question for goods: can an item sold or eaten on the death tick also reach the heir? Inspect, then test.
3. Tests with a control: pay and die, earn and die, and die without a trade. At least two kinds, one of which does not trade.

## Out of Scope
- Who inherits, and what happens without an heir.
- A priced question that pays nobody (TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING).

## Acceptance Criteria
- The world's coin and items are the same before and after the tick in every scene above; the pay-and-die test fails without the fix.
- The line in the known limitations is removed.

## Related Tickets
- TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END
- TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK
- TCK-20261201-THE-COIN-TOTAL-DROPS-BY-TWENTY-AND-FORTY-ON-NO-BODY-AND-THE-CAUSE-IS-NOT-LOCATED

## Related Docs
- docs/mechanics/03_economic_laws.md, docs/guidelines/intentional_divergences.md 2.111

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS/

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py (`_estate_transfers`), src/core/conservation.py (`_inherit_result`), src/engine/pipeline.py (`_resolve_death_transfers`)

## Assumptions / Open Questions
- Both the estate and its check read the purse the body had when the tick began.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
The heir received the purse and goods its forebear had when the tick began. (`src/systems/lifecycle_systems/lifecycle.py:59` on main, `_estate_transfers`.) What the dying body had already paid, sold or eaten on that tick then existed twice: a meal for 5 made 5 coin out of nothing, and a sold item reached both the buyer and the heir.

## Approach
One rule for every path: the heir gets what the body still holds after everything it paid, sold, ate and received on that tick, coin and goods. The estate and the check that approves it read the same helper. What the heir takes also cancels goods that only arrive on that tick, so they cannot land on the dead body as well.

## Revert Path
Revert the PR. No saved state changes shape.

## Implementation Notes
- Behaviour change: coin and goods the body gains on its death tick now go to the heir. Before, they stayed with the dead body.
- Limits kept: an heir without room for the whole estate takes nothing; an heir that dies on the same tick keeps what it inherits.
- A body cannot be looted on the tick it dies: its corpse is built when the tick is applied, after the heir took the estate.
- Nothing after the resource phase writes a body's inventory, except the settling of the estate. The progression step that sells loot (flag off by default) would settle after the estate is read.
- Clipping: goods that arrive on the death tick and do not fit the body's own bag are not all cancelled, so a dead body can keep a rest that nobody uses. The world total stays right.
- Filed: TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED, TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED.

## Test Summary
- Real engine, one tick, shared runner: four humans (meal, bed, sale, no trade) and a wolf that eats carried meat, each dying of old age with an heir; the control is the same bodies with years left. On the old code the heir gets 20 where 15 is left after the meal.
- Resource phase to apply: old age and a killing blow, heir settled before and after the body. The reviewer ran both new files on main's code: 24 of 30 fail there; the other 6 are the no-trade, no-room and loot cases.
- The reviewer's random probe, 3000 bodies with room at the heir: 1263 coin and 1464 items too many on main; 0 coin and 3 items here, which come from the filed doubling defect.
- 613 passed with main merged, including the check of coin on every tick in whole worlds. Types and code health clean.

## Files Changed
- src/core/inventory.py, src/core/update_models/inventory.py, src/core/conservation.py, src/engine/economy.py, src/systems/lifecycle_systems/lifecycle.py
- docs/mechanics/03_economic_laws.md, docs/simulation/lifecycle_systems_contract.md, docs/engine/known_limitations.md
- tests/mechanic_scenarios/test_the_heir_gets_what_the_dying_body_still_holds.py, tests/unit/resource/test_estate_is_what_the_dying_body_still_holds.py

## Completion Summary
An heir now gets exactly what the dying body has left, so a trade or a meal on the death tick no longer creates coin or goods. The limitation line is removed.
