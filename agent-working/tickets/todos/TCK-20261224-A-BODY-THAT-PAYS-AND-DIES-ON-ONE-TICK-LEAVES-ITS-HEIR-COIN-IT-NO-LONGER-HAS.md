---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS

## Title
A body that pays for something and dies on the same tick leaves its heir coin it no longer has

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P0

## Route
R1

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
- none

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py (`_estate_transfers`), src/core/conservation.py (`_inherit_result`), src/engine/pipeline.py (`_resolve_death_transfers`)

## Assumptions / Open Questions
- Both the estate and its check read the purse the body had when the tick began.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
