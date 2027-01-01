---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP

## Title
A refused purchase is remembered against that shop

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 80-200; layers 2

## Request Summary
rpg-designer's ruling, relayed by rpg-planner (2026-12-26): a purchase a shop refuses is a failed errand to that shop, not a material blocker.

## Scope
- A refused buy (out of stock, not enough coin at the shop) is written to the body's `service_refusals` for that shop.
- The choice of a shop to buy from reads that memory.
- It never bars selling or working at the same shop.

## Out of Scope
A failed-harvest memory; new blocker kinds.

## Acceptance Criteria
- Real kernel, two kinds: a body refused at one shop buys at another, or does not walk back to it, while the memory lasts; control: an unrefused body goes there.
- The reason list stays in data.

## Related Tickets
TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Docs
docs/engine/authoritative_mutation_pipeline_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS

## Related Code Areas
src/core/service_refusals.py, src/systems/strategic_systems/blocker_lifecycle.py, data settings of service refusals, the shop choice for buying

## Assumptions / Open Questions
Read on the code of 2026-12-26; check again before planning.

## Durable state, lifecycle and clocks
Any memory added here names its writer, its lifetime and its end in the plan.

## Problem
`service_refusals` is written only by the inn's eat and rest, and nothing that chooses a shop for buying reads it. The old `out_of_stock` blocker named a record nothing could match and was removed. The old `liquidity` blocker never fired: it compared `result.reason == "LIQUIDITY_EXHAUSTED"`, but the reason value is `liquidity_exhausted`.

## Approach
Use the existing refusal memory; add the buy refusal as a writer and the buy-shop choice as a reader.

## Revert Path
Revert the PR.

## Implementation Notes
Solved on main by #1467 (2ce92d372, TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR), which gave bodies their first errand to buy. No separate memory was needed: a refused buy ends the gear errand with its typed reason, and the errand's own record rests that shop, so the next errand goes to another one. That record bars neither selling nor working there; since TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE those have refusals of their own (divergence 2.355).
Different from the scope: `service_refusals` is not the store, and no reason list in data is needed, because every refusal of the buy ends the errand.

## Test Summary
`tests/mechanic_scenarios/test_a_body_buys_better_gear.py`, real kernel, two kinds: 9 passed on the branch of TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE, merged with main 14ed16c06. `test_refused_at_the_nearer_of_two_shops_it_buys_at_the_farther` is the criterion; `test_a_body_with_the_coin_buys_one_piece_and_wears_it_and_one_that_knows_no_shop_stays` is the unrefused control.

## Files Changed
None for this ticket: no code was needed.

## Completion Summary
A body refused at one shop buys at another. Closed as solved by #1467 after running its scene again.
