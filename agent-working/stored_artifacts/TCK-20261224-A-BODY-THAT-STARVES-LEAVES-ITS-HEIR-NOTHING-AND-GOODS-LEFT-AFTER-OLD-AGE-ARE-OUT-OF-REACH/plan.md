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

# Plan (revision 2)

Depends on: split-stack (merged, #1337: `place_stacks`), the heal fix (#1339) and old age ending the life (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE). After those, every death makes a corpse and an heirless body's goods reach it. No ground drop and no new resolver field.

## 1. Same-tick loot against the heir
At a death-ruling tick N, loot and pickup resolve before lifecycle and read start-of-tick `state.corpses`; the dying body's corpse is written by apply afterwards, so a CORPSE intent is refused `SOURCE_MISSING`. Only INHERIT takes from a body's inventory. A starved body breaks this today: its corpse exists one tick before the ruling, so a looter at N+1 would beat the heir. Step 3 closes it.

## 2. "Heir first, then corpse", in one place
`_inherit_result` (`src/core/conservation.py`):
- A heir that is not alive after this tick takes nothing. "Not alive" = stored `combat.alive` False, or its pending update ends it (`alive_set` False, or `losses_of` >= its hp).
- Otherwise it takes the coin and what `place_stacks` fits into its running bag, per item id. Never `INVENTORY_FULL`; the source is debited only what was taken.
- The rest stays in the dead body's bag, and apply moves it to the corpse with the body meat (existing path).

Heirlooms stay a separate grant, unchanged. A heir that only the hunger drain empties on this tick is not yet known dead here: it receives, and its own ruling passes the goods on next tick.

## 3. The starved corpse is made at the ruling
`apply_plan.py`, the corpse condition on the computed `changes`: (death record newly set and not alive) or (alive flips False, no record, and `passive_death_cause` not newly set). The second arm keeps today's behaviour for any unruled drop.

In between (tick N to N+1) the body reads dead, has no corpse and still holds its goods. A run restored from a checkpoint there rules the death on its next tick and makes the one corpse. Ch01 describes this picture.

## Files
- `src/core/conservation.py`, `src/engine/apply_plan.py`.
- Docs: ch05 succession (every cause; heir first, rest on the corpse; no heir: all on the corpse), ch01 (the in-between tick), `known_limitations.md` (remove the starved-heir line; add: "A refused heirloom is destroyed: the chest path ignores a full bag (unreachable today: no act in the game makes an heirloom)", citing this ticket).
- No parity ledger or divergence edit; name the rows in the PR body.

## Design-fit
Corpse timing is shared (sighting, decay, rising, meat shift one tick for a starved body): `architecture-reviewer` design-fit before code.

## Changed test expectations (named in the PR body)
- `test_split_stack_transfers_conserve_goods.py`, heir with one free slot: takes wood that fits and the 5 coin; the rest on the corpse; docstring.
- `test_estate_is_what_the_dying_body_still_holds.py`: the no-room case (heir gets the coin); the heir-dies-on-the-same-tick case (it takes nothing).
- Anything that expects a starved body's corpse on the alive-to-dead tick shifts by one tick.

State hashes move where a body starves: say so in the PR.

## Risks
A run that ends between N and N+1 shows a starved body with its goods on the record and no corpse.
