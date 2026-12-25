---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH
phase: open
date: 2026-12-25
tags: []
---

# Plan (revision 3)

Depends on: split-stack (merged, #1337: `place_stacks`), the heal fix (#1339) and old age ending the life (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE). After those, every death makes a corpse and an heirless body's goods reach it. No ground drop and no new resolver field.

## 1. Same-tick loot against the heir
At a death-ruling tick N, loot and pickup resolve before lifecycle and read start-of-tick `state.corpses`; the dying body's corpse is written by apply afterwards, so a CORPSE intent is refused `SOURCE_MISSING`. Only INHERIT takes from a body's inventory. A starved body breaks this today: its corpse exists one tick before the ruling, so a looter at N+1 would beat the heir. Step 3 closes it.

## 2. "Heir first, then corpse", in one place
`_inherit_result` (`src/core/conservation.py`):
- A heir that is not alive after this tick takes nothing. "Not alive" = stored `combat.alive` False, or its pending update ends it (`alive_set` False, or `losses_of` >= its hp).
- Otherwise it takes the coin and what `place_stacks` fits into its running bag, per item id. Never `INVENTORY_FULL` (INHERIT only), and when nothing moves no result at all is recorded; the source is debited only what was taken, coin in full. `_inherit_result` gets `target_inventory` (the running bag, which carries what earlier intents of the tick already gave) in place of the `inventory_full` flag, so several dead with one heir, and an heir that also trades or loots on the tick, share the same room.
- The rest stays in the dead body's bag, and apply moves it to the corpse with the body meat (existing path).

Heirlooms stay a separate grant, unchanged. A heir that only the hunger drain empties on this tick is not yet known dead here: it receives, and its own ruling passes the goods on next tick.

## 3. The starved corpse is made at the ruling
`apply_plan.py`, where today a flip of `alive` makes the corpse. Two cases, and a corpse id already in `state.corpses` is never written again:
- **Flip on this tick** (as today), except a deferred one: the body is `lifecycle.active`, this tick's changes newly set `passive_death_cause`, and no death reason is set.
- **The deferred ruling:** the body entered the tick with `alive` False and a `passive_death_cause`, and this tick sets its death record.

So an unruled body that dropped earlier (no passive cause) gets its one corpse at the flip and none again when it is later ruled, at old age for instance.

Who rules it: `resolve_lifecycle` walks every `lifecycle.active` entity, and the phase is `must_run_every_tick` with no feature flag; activity, distance and action scheduling do not enter. A body that is not active would never be ruled, so it gets its corpse at the flip (the first case). A starved body that reaches maximum age on N+1 is recorded `OLD_AGE` and still gets one corpse.

A checkpoint written by the old code between a starved corpse and its ruling: the corpse is in the prior state, so it is not overwritten.

In between (tick N to N+1) the body reads dead, has no corpse and still holds its goods. A run restored from a checkpoint there rules the death on its next tick and makes the one corpse. Ch01 describes this picture.

## Files
- `src/core/conservation.py`, `src/engine/apply_plan.py`.
- Docs: ch05 succession (every cause; heir first, rest on the corpse; no heir: all on the corpse), ch01 (the in-between tick), `known_limitations.md` (remove the starved-heir line; add: "A refused heirloom is destroyed: the chest path ignores a full bag (unreachable today: no act in the game makes an heirloom)", citing this ticket).
- No parity ledger or divergence edit; name the rows in the PR body.

## Design-fit
Corpse timing is shared (sighting, decay, rising, meat shift one tick for a starved body): `architecture-reviewer` design-fit before code.

## Changed test expectations (named in the PR body)
- `test_split_stack_transfers_conserve_goods::test_an_heir_with_one_free_slot_inherits_none_of_three_part_full_stacks`: takes what fits and the 5 coin, the rest on the corpse.
- `test_estate_is_what_the_dying_body_still_holds::test_goods_and_coin_gained_on_the_death_tick_stay_with_the_body_when_the_heir_has_no_room`: the heir gets the coin.
- `test_estate_is_what_the_dying_body_still_holds::test_an_heir_that_dies_on_the_same_tick_keeps_what_it_inherits`: it takes nothing.
- Starved corpse one tick later: a search of the tests (starvation words with corpses) finds none that asserts it on the flip tick. `test_passive_consequences::test_corpse_spawning_on_death` and `test_carcass_and_meat::test_a_death_through_the_apply_path_leaves_the_kinds_meat_on_the_corpse_whatever_the_cause` drop `alive` with no passive cause, so they keep. By reading; a run after the code confirms, and any other one comes back to the planner before it is changed.

State hashes move where a body starves: say so in the PR.

## Risks
A run that ends between N and N+1 shows a starved body with its goods on the record and no corpse.

## Seams
None: no function newly called from outside its module.
