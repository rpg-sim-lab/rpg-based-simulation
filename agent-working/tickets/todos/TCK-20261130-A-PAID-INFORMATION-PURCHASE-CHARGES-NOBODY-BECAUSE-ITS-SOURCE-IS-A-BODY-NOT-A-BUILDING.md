---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING
phase: open
date: 2026-11-30
tags: [economy]
---

# TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING

## Title
A paid information purchase charges nobody, because its source is a body, not a building

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30, post-M1, on rpg-designer's ruling (drafts/rpg-designer-class-a-repro-rulings.md, sha256 4487548b). Found while reproducing TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION. Not HARD: coin is conserved, the buyer just pays nothing. Economy depth, so it waits (owner 11-24).

- EXECUTED (lane A, main 6d7b8f93c, constructed state, living control at phase level and through the real pipeline): the purchase is accepted, the seeker stays at 100 coin and the provider at 50. The lead is delivered and the project removed.
- INSPECTED: `_service_result` (src/core/conservation.py) debits `paid = 0` when `is_no_payee` is True; the intent's source is the provider's body id (src/engine/pipeline_phases/paid_information.py:172), which isn't a building, and no treasury is named. Divergence 2.217 accepts and counts a no-payee service; it doesn't name this one.
- The parity ledger is wrong: TOWN-182 (P1, status `verified`) says paid information deducts gold. Its cited test only checks the intent's `gold_cost > 0`, not a debit (the designer read it).

## Scope
1. The designer's payee rule: who is paid (the provider's own purse?), and what a purchase without a payee does.
2. The fix that follows, with a test on the APPLIED debit and credit (not on the intent), plus the refusal when the purse is short.
3. TOWN-182 to `divergent` with a note, or back to `verified` with the fix; not edited alone to look right. The docstring of paid_information.py ("deducts gold") with it.

4. The second path (found 2026-12-24 by TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END): with `ENABLE_INFORMATION_INTENT_EXECUTION` on (off by default), `ASK_INFORMATION` debits the asker directly and credits nobody, so the price is destroyed. One shipped source has a price (`traveling_merchant_rumors` in `urban_political`, 5 gold). The same payee rule must cover it, and the test that pins today's loss changes with it.

## Out of Scope
- The kill-final question (closed, not reproducing, for the coin claim).
- TCK-20261101-PAID-INFORMATION-TRANSFERS-WITH-NO-DISTANCE-TEST (distance).

## Acceptance Criteria
- A living buyer's committed coin falls by the price and the payee's rises by the same, or the service is refused; a test fails without the fix.
- TOWN-182's status and evidence match the code.

## Related Tickets
- TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION
- TCK-20261118-A-SERVICE-PAYMENT-WITH-NO-PAYEE-DESTROYS-COIN (done; divergence 2.217)
- TCK-20261101-PAID-INFORMATION-TRANSFERS-WITH-NO-DISTANCE-TEST
- overlap scan: search_docs (paid information purchase gold_cost debit) and a grep of INFORMATION_PURCHASE; nothing open covers the debit.

## Related Docs
- docs/mechanics/03_economic_laws.md, docs/mechanics/resource_conservation_contract.md (no payee), docs/guidelines/intentional_divergences.md 2.217, docs/parity_ledger/town_resource.yaml (TOWN-182)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/kill_final_repro/ (scripts 784436d0, 23cd5f44; out_paid_information.json)

## Related Code Areas
- src/engine/pipeline_phases/paid_information.py, src/core/conservation.py

## Assumptions / Open Questions
- Id collision: `is_no_payee` tests an int id in state.buildings. Compiled buildings start at 20000 and body ids are small, so a collision needs a body id that high (inspected by the designer, not shown).

## Durable state, lifecycle and clocks
- No new durable state expected; the coin fields exist already.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
