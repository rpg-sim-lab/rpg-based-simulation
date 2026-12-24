---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK
phase: done
date: 2026-11-18
tags: []
---

# TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK

## Title
When a corpse decays, its gold becomes a ground purse and its raw meat leaves through MEAT_DECAYED, but every other item it holds disappears with no typed sink, so atomic conservation cannot balance from the records

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Found by rpg-planner-ubuntu while designing the M1 births undead-from-corpse origin (relayed by lead-planner-u24, 2026-11-18). rpg-planner confirmed it by a code read on main 99a83adc9; it was not measured.
- `src/engine/world_dynamics.py::WorldDynamicsSystem._decay_corpses` (~:345-361): a corpse whose decay tick is reached goes into `corpses_remove`. Only `corpse.gold > 0` is carried out, as a `GroundItemState` purse (EXCH-02, ruling 61).
- `_meat_decayed_events` (~:40-49): raw meat left on the corpse leaves through the typed MEAT_DECAYED / `CORPSE_DECAY` sink (decision 44, ch. 03 "Sink").
- Nothing else in `corpse.items` (equipment, potions, materials, any non-meat item) gets a ground item, an event or a sink. It leaves the world when the body is removed.
- ch. 03 (Atomic Conservation) says every unit leaves through a typed, recorded sink. So this is a conservation-law gap, not a balance choice.
- The undead-from-corpse origin (owner Q-R5 "Corpse only now", #715) inherits the same body lifecycle. Under the final Q-R6 ruling (b), the births rising path drops every non-gold, non-meat item as a ground item through one shared helper, and its R2 row bars all three. This ticket brings decay onto the same helper.

## Scope
1. Evidence, with no behaviour change: on the 3 standard cells at 5000 ticks, count the non-meat item units on corpses at their decay tick, by item_id. Also check whether HardLawMonitor's conservation check covers corpse items at all, and why it doesn't fire.
2. LAW SET by rpg-designer (2026-11-18, the final Q-R6 ruling (b), relayed by lead-planner-u24). A decaying corpse's non-meat, non-gold items become ground items at its tile, carrying the source entity and the tick, like the ruling-61 purse. They go through ONE shared ground-item helper, the same one the births undead-rising path uses, so decay and rising follow one law. The typed CORPSE_DECAY sink per item is NOT the fix. Gold stays the purse and raw meat stays MEAT_DECAYED. Sequencing: the M1 births PR introduces the helper. Whichever of births and this ticket lands second reuses the other's helper. Still open: whether this is HARD for M1 (rpg-designer).
   SAME-TICK ORDER (rpg-planner, 2026-11-18, code read on main): `_decay_corpses` runs in world_dynamics BEFORE the transfers resolve. economy.py `_without_decay_of_looted_bodies` (~:282) later drops the MEAT_DECAYED record for a body that a same-tick CORPSE loot takes, or that a meal re-adds (TCK-20261022-NO-MEAT-DECAYED-RECORD-FOR-A-CARCASS-RE-ADDED-ON-ITS-DECAY-TICK). If ground items are dropped at world_dynamics time, a body looted or re-added on its decay tick would DUPLICATE its goods. The drop has to follow the same applied-outcome rule. The likely place is the post-transfer step in resource_transactions, where rpg-designer-ubuntu put the births rise (the end of resource_transactions, after that filter). Tests: a body looted on its decay tick leaves no ground items; a re-added body leaves none until it really decays.
   CALL POINT (rpg-designer, 2026-11-18): the decay fix calls corpse_remains at the post-transfer point, economy.py ~:283, where removals are final. It is NOT called inside world_dynamics' _decay_corpses. That keeps "decay uses the same ground-item helper" consistent with the call rule, and keeps births' 2 pinned tests green.
   ADOPTED by births (risen design 411deb11 §8, relayed 2026-11-18): corpse_remains() is called only after decay's post-transfer filter, on corpses that leave by the applied outcome, never at world_dynamics time. This ticket's reuse is bound by that rule: either a post-transfer drop or a ground-item undo. rpg-designer also ruled that a meat sink names its cause: this ticket's decay path writes MEAT_DECAYED with cause "decay", and births' rising path writes cause "risen".
3. Fix, tests (a decayed corpse holding a non-meat item leaves a ground item at its tile with source entity and tick, and conservation balances), ch. 03 text, parity and divergence.

## Out of Scope
- TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME (a different decay-tick defect).
- The undead origin itself (M1 births PR, ubuntu lane), apart from sharing its ground-item helper.

## Acceptance Criteria
- No item leaves the world at corpse decay: every non-meat, non-gold item becomes a ground item at the corpse tile (source entity, tick) through the shared helper. A test pins it.
- The step 1 count is delivered before the fix.

## Related Tickets
- TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (the undead-from-corpse origin rides it)

## Related Docs
- docs/engine/known_limitations.md §1.2 (the limits line until this lands); docs/parity_ledger/town_resource.yaml TOWN-211 (divergent until this lands)
- docs/mechanics/03_economic_laws.md (Atomic Conservation; raw meat Source/Sink, CORPSE_DECAY)

## Related Stored Artifacts
- none

## Related Code Areas
- src/engine/world_dynamics.py (_decay_corpses, _meat_decayed_events), src/engine/economy.py (resource_transactions, _without_decay_of_looted_bodies), the conservation checks in src/observability/

## Assumptions / Open Questions
- How many non-meat items corpses actually hold at decay is unmeasured. A body that is looted first loses nothing.
- Whether this is a HARD error for M1 (owner #715 6936893143: deeper issues go to Phase 3 unless they are hard errors). rpg-designer rules.

## Durable state, lifecycle and clocks
No new field. Goods of a decayed body become `ground_items` entries at the tick the body leaves the world; they last until taken, as purses did. The items take their ids from the existing `next_item_instance_id` counter, which is saved with the state.

## Problem
A body that decayed took every item except its coin and raw meat out of the world. And its coin was put on the ground before the loots and meals of that tick were settled, so a body looted or eaten at on its decay tick had its coin twice.

## Approach
One step at the end of the resource transactions phase leaves the coin and the items of each body that is really gone, through the helper the risings use. The decay step itself only names the bodies.

## Revert Path
Revert the PR.

## Implementation Notes
rpg-planner's terms (dispatch, 2026-12-24):
- WAIVED by rpg-planner: the count on 3 standard worlds (scope 1 and the second acceptance criterion). Reason: the law is set, and the fix is the same whatever the count.
- One shared helper (`corpse_remains`), called where removals are final, never in the decay step. Evidence: CI, one real-kernel scenario with a control, one independent review; no full-world run. Divergences and the parity ledger are not edited here; the PR names the row (TOWN-211).
- The coin found twice: prove it with a test that fails on main, count all coin, move the purse to the same step, and name it in the PR as its own change.

Why no conservation check fired (scope 1): `HardLawMonitor` has no conservation law for items or coin; its only law on coin is that no purse goes below zero. `RunLedger` counts coin (at the run end) and raw meat on bodies, and no other item. So nothing was looking.

What was built:
- `corpse_goods.leave_decayed_goods` runs in the resource transactions phase between the transfers and the risings. The planned place was inside `economy.py`; births' guard test forbids the helper there, and the phase already runs the risings at this point.
- It leaves out a body an accepted loot or meal touched this tick, and one that is put back. A body that stays because of a meal leaves its goods on the next tick.
- The phase is skipped on quiet ticks, so a decay now makes it run (`decay_triggers_phase`), as a rise check does.
- The second resolution of transfers, after deaths, resolves transfers only. Before, it called the whole phase, which would have left the goods twice.

- The purse is left after the items, because a body acts on the last thing left on a tile: an item it cannot carry must not hide coin, which always fits (found by the independent review).

Limits, in `known_limitations.md`: nothing clears ground items; and an item a body cannot carry hides an older item or a corpse on the same tile from it. Risings could already cause the second one.

Item ids come from the item counter (starts at 1); resource nodes start at 10000 in the compiled worlds. A clash needs about ten thousand dropped stacks in one run.

## Test Summary
- Kernel scenario, default flags, seed 42: a human and a wolf die carrying coin, wood and ore; both bodies decay, and everything they carried is on the ground (control: the same two, fed). A wolf's meal with the decay tick before, on and after it.
- Unit: plain decay, looted whole, looted in part, eaten at, a refused loot, meat, two bodies on one tick, not yet due, the phase running on a decay tick, the second settling of transfers after deaths. On main's code 9 of the first 11 fail, and all three meal scenarios fail.
- Wide run (all test files that touch bodies, phases and ground items): 2564 passed, 1 failed. The failure was a list that wants a reason for each reader of all bodies; the two new readers are now listed as world rules.
- After the review points were fixed: all unit tests of the engine and resource folders, 2807 passed. After merging main (#1289): the 7 test files that touch either change, 62 passed.
- Independent review: 400 random worlds with loots, meals, refusals and inheritances around decay ticks: no coin or item made or lost here, 400 of 400 wrong on main. Its four findings are fixed or written as limits.

## Files Changed
- `src/engine/corpse_goods.py`, `phase_graph.py`, `pipeline.py`, `pipeline_phases/resources.py`, `world_dynamics.py`
- Tests: `test_a_decaying_body_leaves_its_goods.py` and `test_decayed_body_leaves_its_goods.py` (new), `test_corpse_gold.py`, `test_true_map_place_lookups_have_an_allowlist.py`
- Docs: Bible ch03 and ch05, `known_limitations.md`

## Completion Summary
A body that decays leaves its coin and every item except raw meat on the ground where it lay. Coin is no longer created when a body is looted or eaten at on the tick it decays.
