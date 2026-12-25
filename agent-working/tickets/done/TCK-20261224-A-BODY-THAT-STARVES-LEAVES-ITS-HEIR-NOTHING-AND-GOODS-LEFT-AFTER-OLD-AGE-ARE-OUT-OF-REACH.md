---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH

## Title
A body that starves leaves its heir nothing, and goods left after a death of old age are out of reach

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 11; src small; layers 2

## Request Summary
Found while writing the real-kernel scenario of TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED; filed by rpg-planner-ubuntu, not dispatched. Where the goods of a dead body go depends on how it died, and two of the three ways leave the estate rule (EXCH-02, the heir inherits what the body still holds) unmet. No goods are created or destroyed: they are counted, but in the wrong place or out of reach.

Measured with the real kernel, default flags, frontier_living_world, seed 42, a body holding wood 7, 8 and 13 and 5 coin (28 wood):
- Old age, heir with room: the heir gets 28 wood and 5 coin (tests/mechanic_scenarios/test_split_stack_transfers_conserve_goods.py, control arm). No corpse is made.
- Old age, heir with too little room: the INHERIT is refused whole and 28 wood and 5 coin stay on the dead body's own record (same file, treatment arm). Nobody can reach them.
- Old age, no heir and no bond (so no default heir): 28 wood and 5 coin stay on the dead body's record, no corpse (goblin, 2 ticks). Probably the more common case.
- Starvation, heir with room: the body dies at tick 150; the corpse holds 28 wood and 5 coin and the heir gets nothing, also 2 ticks later (goblin and goblin heir). The apply step that records the starvation also makes the corpse and empties the bag on that tick; the life step rules the death on the next tick from the recorded cause and settles the estate from an empty bag.
- Killing, heir with room: the heir gets 28 wood and 5 coin and the corpse is empty (a 1-HP human among goblins, killed at tick 6). The life step rules a combat death on the same tick, before the corpse is made.

## Scope
1. A starved body's estate is settled like a killed body's: the heir gets what the body held when it died.
2. Goods no heir takes after a death of old age (refused, or no heir) end up somewhere reachable, by the rule chosen in point 3.
3. The game rule, open, for rpg-planner (or the owner): should an heir have a claim on goods lying on a corpse, or does whoever reaches the corpse first take them? Suggestion recorded: a death of old age leaves a corpse like any other death, so every death follows one rule and all goods stay reachable.

Ruling (rpg-planner, 2026-12-25): one rule for every cause of death and every kind.
1. The heir takes what it can carry. The heir is the one set, or the default heir of ch05's succession rule.
2. The rest lies with the corpse; when the death leaves no corpse, on the tile. Nothing stays on a dead body's record.
3. No heir: everything goes to the corpse or the tile.
4. The body's own meat is not part of the estate; it stays with the corpse (ch03, meat from bodies).
Not an owner question: ch05 already gives the goods to the heir. It names only OLD_AGE and COMBAT, so the starved case is a gap, and unreachable goods break conservation (EXCH-02). Correct that line in ch05 in the same PR.
Keep the order "heir first, then corpse" in one place, so that it could be turned round later.
Acceptance: one real-kernel scenario with default flags, killed, starved and old age, at least two differing kinds, one heir that cannot carry it all, and a control on the old code. Total goods and coin before the death equal those after it, and each leftover can really be picked up by somebody. Move things only through the typed transfer; no second path. State hashes move; say so.
For the plan: check whether a loot in the same tick can take goods the heir is also given, and name which phase wins.

Planner additions (2026-12-25): the old-age and no-heir cases are solved by TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE. Add one limits line to docs/engine/known_limitations.md: a refused heirloom is destroyed (unreachable today: no act in the game makes an heirloom).

## Design-fit verdict
Read-only review of plan revision 2 (`9973dd406`) by `architecture-reviewer`, 2026-12-25. **First verdict: changes needed; the shape fits.**
- High: a body that dropped unruled already has its corpse; ruled later (old age) it would get a second one with the same id, overwriting the goods on the first.
- Medium: the resolver got only a full-bag flag, not the heir's running bag.
- Low: test rows missing.
Changed in revision 3 (`dec0d7e0a`): the corpse is decided in one place (a flip, unless deferred; or the deferred ruling) and an existing corpse is never written again; the resolver takes the running bag; rows added. `rpg-planner-ubuntu` read revision 3: OK, code may start.
An estate of which nothing moves (no coin, nothing fits) records no result at all, neither refusal nor accepted inheritance (rpg-planner, 12-25), so the rejection table row `inherit_heir_inventory_full` is removed and a test of its own replaces it.

## Run cleanup (S12)

Second cleanup 2026-12-25: 291 run folders written by this seat's wide goods run, ids in `s12-runs-ids.txt` under the second heading. Kept: the two cited recorder runs, the 25 older folders and `data/runs/workers` (not a run).

Run ids of this session deleted on 2026-12-25 (uncited, older than the running test pass): listed in the ticket's stored artifacts, `s12-runs-ids.txt`.

## Out of Scope
- Giving a refused estate to a second heir (not asked).
- Looting itself: nothing in play sends a body to loot a corpse for goods yet.

## Acceptance Criteria
- A real-kernel scenario with two kinds: a starved body's heir with room receives the estate; a control with a killed body gives the same result.
- After a death of old age with a refused estate, and with no heir, the goods are on a corpse (or wherever point 3 decides), and world totals are unchanged.
- The limits line in docs/engine/known_limitations.md is removed.

## Related Tickets
- TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED (found here)
- TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS (the estate is what the body holds after the tick's own payments)
- TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Related Docs
- docs/engine/known_limitations.md
- docs/mechanics/03_economic_laws.md (EXCH-02)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH/ (investigation.md, plan.md, test_plan.md, s12-runs-ids.txt)

## Related Code Areas
- src/systems/lifecycle_systems/lifecycle.py (_apply_death, _estate_transfers, _select_default_heir)
- src/engine/apply.py (passive starvation cause), src/engine/apply_plan.py (corpse made when a body goes from alive to dead)

## Assumptions / Open Questions
- Point 3 is a game rule and is not decided here.
- Hazard deaths were not measured; by the code they are ruled on the same tick like a killing.

## Durable state, lifecycle and clocks
No new durable field. A starved body's corpse is now made on the tick the death is ruled, one tick after hunger empties it; until then the dead record keeps its goods. State hashes move.

## Problem
Where a dead body's goods went depended on how it died. A starved body left its heir nothing (src/engine/apply_plan.py:97 and the passive cause in src/engine/apply.py), and an heir who could not carry everything got nothing while the goods sat where nobody could reach them.

## Approach
One rule for every cause of death and every kind: the heir takes what fits, through the existing typed transfer, and the corpse holds the rest. One place decides when the corpse is made, after the estate has moved.
Leaves out: looters taking only what fits (`_what_fits` will also serve them, in a later PR, by ruling), and a second heir.

## Revert Path
Revert the PR: no data shape changes; corpses already made stay valid.

## Implementation Notes
- `_inherit_result` takes the heir's running bag; a dead heir takes nothing.
- `ApplyPlanBuilder._makes_body` is the one corpse decision; an existing corpse is never written again.
- An estate of which nothing moves records no result (`ResourceTransactionSystem._note_accepted`).

## Test Summary
Result: after merging main, gates OK (type, health, import contracts 17 kept, 0 broken); resource, engine, economy, mechanic scenarios, observability and architecture: 5594 passed, 5 failed under two workers (one time limit, one corpus run, three OFF-import probes), all passing when run alone (9 passed). A wider run before the merge, with integration, strategic and api: 8227 passed, 3 failed (two OFF-import probes, passing alone, and the corpse-id allowlist entry, since added).
Kernel scenario: tests/mechanic_scenarios/test_every_estate_goes_to_the_heir_first_then_the_corpse.py (human and wolf).
Changed expectations: split-stack heir test (now takes wood 20 and the coin, corpse holds wood 8); estate tests for a full heir (coin now moves) and a dying heir (takes nothing); rejection row `inherit_heir_inventory_full` removed (was refused `INVENTORY_FULL`; now nothing is recorded and the goods end on the corpse); one allowlist entry for `_makes_body` reading a corpse id.

## Files Changed
src/core/conservation.py, src/engine/apply_plan.py, src/engine/economy.py; docs ch01, ch05, known_limitations; tests as above.

## Completion Summary
Every death now settles its estate the same way: the heir takes what it can carry and the corpse holds the rest, for starvation, killing and old age. Goods and coin totals are unchanged by a death.
Known gap: a refused heirloom is destroyed (unreachable today; limits line).

