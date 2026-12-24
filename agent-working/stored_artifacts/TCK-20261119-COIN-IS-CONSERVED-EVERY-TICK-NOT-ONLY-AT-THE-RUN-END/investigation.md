---
status: historical
layer: observability
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261119-COIN-IS-CONSERVED-EVERY-TICK-NOT-ONLY-AT-THE-RUN-END
phase: done
date: 2026-12-24
tags: []
---

# Investigation

- V6 read only the first and last totals of a run.
- The purse is held at 0 or more when an update is applied, so two debits on one tick could in principle take less than was credited.
- The only negative coin written outside the resolver is the price of a question (`ASK_INFORMATION`). The phase that runs it is behind `ENABLE_INFORMATION_INTENT_EXECUTION`, off by default.
- With the flag on, through the real pipeline, a question and a meal at 5 gold each on one tick:

| purse | left | inn earns | coin in the world |
|---|---|---|---|
| 10 | 0 | 5 | -5 |
| 5 | 0 | 0 (meal refused) | -5 |

- So a debit written outside the resolver never cuts a payment, but the question's price is destroyed.
- A second resolver pass can: a body with 10 gold buys a meal for 5 and dies on that tick. The inn gets 5, the heir gets 10, and the world gains 5. Without the meal the world gains nothing. Filed as TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS.
- The other direct writers (debts and upkeep in the town phase) credit a purse and debit the treasury by the same amount.
