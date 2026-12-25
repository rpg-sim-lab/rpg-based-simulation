---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH
phase: open
date: 2026-12-25
tags: []
---

# Test plan (revision 2)

1. Real kernel, default flags: killed, starved and old-age bodies of at least two kinds; one heir that cannot carry it all, one dead heir, one without a heir. Goods and coin before == heir + corpse + tile after; each leftover can be picked up. Control: the same scene on the old code.
2. A starved body: no corpse on tick N, one on N+1; a loot at N+1 gets `SOURCE_MISSING` and the heir gets the goods.
3. Checkpoint taken between N and N+1, restored: ruled on the next tick, one corpse, goods exactly once.
4. Unit: the resolver's partial take balances; a dead heir takes nothing.
5. A starved body that is not due to act on the ruling tick is still ruled and gets its corpse.
6. A person and a non-person kind starve, each with an heir (real kernel).
7. Two dying bodies, one heir with room for only one of them: the rest is on the right corpse, world total conserved; an heir that loots on the same tick shares the room.
8. An unruled dead body later reaching maximum age: one corpse, its goods kept. A starved body reaching maximum age on N+1: one corpse.
9. Two dying bodies naming each other take nothing; an heir emptied by hunger on the same tick passes the goods on.

Changed expectation (rpg-planner, 12-25): the rejection-table row `inherit_heir_inventory_full` is removed. Old: refused `INVENTORY_FULL`. New: no refusal and no accepted inheritance, nothing moves, the goods end on the corpse, and the estate is not tried again. Test: `test_an_estate_of_which_nothing_fits_is_not_counted_as_a_refusal`.
