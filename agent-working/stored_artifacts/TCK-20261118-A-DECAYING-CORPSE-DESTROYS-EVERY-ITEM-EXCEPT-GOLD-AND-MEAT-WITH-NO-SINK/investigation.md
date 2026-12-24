---
status: historical
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK
phase: done
date: 2026-12-24
tags: []
---

# Investigation

Read on main 69ff85707 and measured with a probe and the tests.
- Plain decay: 2 wood and 3 iron ore are gone, the coin is a purse.
- Body looted whole or in part on its decay tick: all coin goes from 7 to 14. The decay step wrote the purse before the loot was settled, and the loot gave the looter the same coin.
- In the real kernel (main 3e984abd1, seed 42, default flags): a hungry wolf eats at the body at tick 10. With the decay tick on 10, all coin is 14 at tick 10 and 7 again at tick 11, because the second purse replaced the first (both take the body's id). If somebody takes the first purse before that, or loots the body instead, the extra coin stays.
- Every accepted loot or meal either removes the body or puts a smaller one back, so the accepted results of the tick name every body to leave out.
- No conservation law covers items or coin in `HardLawMonitor`; `RunLedger` counts coin at the run end and raw meat.
