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

# Plan

**Depends on** the split-stack ticket (branch `rpg-ubuntu-2-split-stack-room`): `place_stacks` is not on origin/main yet. Build on top of it.

## 1. Same-tick loot against the heir

No loot can beat the heir once the corpse waits for the death ruling (step 3 below).

- At a ruling tick N, loot and pickup resolve first (`pipeline.py:391`), but they read start-of-tick `state.corpses` and `state.ground_items` (`conservation.py`, GROUND_ITEM `:411-426`, CORPSE `_corpse_result` `:206-227`). The dying body's corpse and its dropped goods do not exist yet: they are written by apply, after lifecycle (`pipeline.py:428`, `apply_plan.py:397`). A CORPSE intent is refused `SOURCE_MISSING`. No transfer takes from a body's inventory except INHERIT. So nothing is copied or lost.
- Today a starved body breaks this: its corpse exists from tick N, and a loot or meal at N+1 resolves before lifecycle. Any "heir takes from the corpse" design would let the looter win. Hence step 3.

## 2. One place for "heir first, then corpse"

**`_inherit_result` (`src/core/conservation.py:143`)**, fed by one estate intent per death from `LifecycleSystem._estate_transfers`.

1. Lifecycle always emits the INHERIT intent for a body with goods or coin: on the heir's update, or, with no usable heir, on the dead body's own update (`source_id == receiver`). No new intent field.
2. The resolver decides what the receiver takes: nothing if it is the dead body itself, or if it is dead after this tick (pending death record or `combat.alive` False). Otherwise coin, plus what `place_stacks` fits into its running bag; `taken = carried - left_over` per item id. Accepted; never `INVENTORY_FULL`. `source_debit` debits only what was taken.
3. The rest: if the dead body is not alive after the tick, it stays in the bag and apply moves it to the corpse (existing path). If it is still `combat.alive` (old age), the result carries it as ground items and a purse, and debits it from the body in the same result.

Order of moves is therefore written once: take, then leave. To turn it round later, change this function.

Typed transfer only: the drop is a new field on the transient `TransactionResult` (`ground_add`), collected by `economy._apply_world_effects` / `_trial_group` into `ground_items_add_or_update`. Build the records with a helper split out of `corpse_remains` (`corpse_goods.py:30-51`): purse id `1000000 + e_id`, items from `next_item_instance_id` (take the max with the update's value, the decay drop may have used some), purse last. No second writer.

Body meat is added only at corpse creation (`apply_plan.py:100`), so it is never in the estate. Meat the body was carrying is ordinary goods.

## 3. How each cause reaches it

- One predicate, "alive after this update", the formula of `patches.py:439`, used by the resolver.
- Combat, DEFEAT, hazard: unchanged path; ruled and corpse made on the same tick.
- Starvation: apply must **not** make the corpse on the tick the passive cause is first recorded with no death record. It makes it on the tick the death record is set (N+1).
- Corpse condition in `apply_plan.py:397`, on the computed `changes`: (death record newly set and not alive) **or** (alive flips False, no record, and `passive_death_cause` not newly set). The second arm keeps today's behaviour for any unruled drop.
- A starved body that also reaches max age at N+1 is not alive, so it gets a corpse as today.
- Old age: no corpse; drop on the tile (step 2.3).

## Durable records and design-fit

No new durable record or field. It does add a resolver outcome (`ground_add`) and changes when apply creates a corpse, which depends on lifecycle's record. Recommendation: treat it as a shared-mechanism change and run `architecture-reviewer` design-fit before code (`docs/guides/delivery_process.md`, "Design-fit review"). All files route to rpg.

## Files

- `src/core/conservation.py`: split, drop, result field.
- `src/engine/economy.py`: collect `ground_add` (commit loop and group trial), item id counter.
- `src/engine/corpse_goods.py`: shared goods-to-ground helper.
- `src/systems/lifecycle_systems/lifecycle.py`: always emit the estate intent.
- `src/engine/apply_plan.py`: corpse condition.
- Docs: ch05 `:217` (every cause, heir first, rest to corpse or tile) and `:244-245` (no heir); `known_limitations.md:103` removed; a new entry in `intentional_divergences.md` (starved corpse one tick later, partial inheritance, old-age drop); parity ledger `progression.yaml`/`town_resource.yaml` if an entry covers it.

## Expected test-expectation changes

- `tests/mechanic_scenarios/test_split_stack_transfers_conserve_goods.py::test_an_heir_with_one_free_slot_inherits_none_of_three_part_full_stacks`: now takes wood 20 and 5 coin, wood 8 on the tile; rename and fix the module docstring.
- `tests/unit/resource/test_estate_is_what_the_dying_body_still_holds.py::test_goods_and_coin_gained_on_the_death_tick_stay_with_the_body_when_the_heir_has_no_room`: heir now gets the coin.
- Same file, `test_an_heir_that_dies_on_the_same_tick_keeps_what_it_inherits`: under Q1 the dying heir takes nothing.
- Same file, `_goods` helper and old-age cases: check ground records too.
- Run, expected unchanged: `test_the_heir_gets_what_the_dying_body_still_holds.py`, `test_inheritance_moves_goods_once.py`, `test_resolver_every_accepted_result_balances.py` (its `gold_net` must count `ground_add`), `test_corpse_gold.py`, `test_carcass_and_meat.py`, `test_passive_death_cause_and_rebirth_defeat_lifecycle.py`, `test_lifecycle.py`, `test_decayed_body_leaves_its_goods.py`.

State hashes and goldens move: say so in the PR.

## Open questions for rpg-planner

- **Q1.** A heir that dies on the same tick (or is already at 0 HP, unruled). Proposed: it takes nothing, goods go to the corpse or tile. Today a heir dying of old age keeps them on its record, which the ruling forbids.
- **Q2.** Old age leaves no corpse, so no body meat, against ch03 `:83` "whatever the cause". Proposed: leave as is and state it as a limit.
- **Q3.** A starved body's corpse (and so its meat) appears one tick later. Acceptable? The alternative lets a same-tick looter beat the heir.
- **Q4.** A heir that takes only part: heirlooms stay a separate all-or-nothing CHEST grant. Proposed: out of scope.

## Risks

- A run that ends between N and N+1 shows a starved body with its goods still on the record and no corpse.
- Code that expects a corpse on the alive-to-dead tick (ledgers, carcass sighting, rising timers) shifts by one tick.
- Several dropped records on one tile: an item a picker cannot carry hides those under it (TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE).
- Dropped goods never decay (known_limitations line 24), so old-age drops accumulate.
