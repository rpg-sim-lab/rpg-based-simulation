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
