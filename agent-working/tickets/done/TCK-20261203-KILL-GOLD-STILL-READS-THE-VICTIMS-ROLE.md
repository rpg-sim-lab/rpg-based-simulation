---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: done
date: 2026-12-03
tags: [progression]
---

# TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

## Title
Kill gold still reads the victim's role, and the AOE gold multiplier is hard-coded

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner from rpg-designer's levelling step 2 design read (drafts/rpg-designer-levelling-step2-fight-xp-design-read.md d76a8c28, §3; inspected on 078210b4b). Step 2 (TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES) moves kill XP off roles. It leaves gold role-keyed on purpose, because the owner put economy depth after the RPG core.

## Scope
- CombatRewardClassificationService's gold_multiplier and gold_eligible (MONSTER 5, HERO 50, NONE 0, hostile 5) read EntityRole.
- The AOE kill gold is a hard-coded `evolution_level * 5` (combat.py:478, :543).
- Move both to data, and replace the role read with a property read. Then drop the name_switch_allowlist entries for combat_rewards.py, with testing-planner.

## Out of Scope
XP (step 2). Economy balance.

## Acceptance Criteria
1. No gold grant reads a role or kind name.
2. The values live in data.
3. The allowlist entries are removed by testing-planner.
4. Expectation changes go as owner asks.

## Related Tickets
TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES; TCK-20261203-THE-XP-CURVE-KILL-GRANTS-AND-LEVEL-UP-GAINS-LIVE-IN-DATA.

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/03_economic_laws.md.

## Related Stored Artifacts
.claude/handover/drafts/rpg-designer-levelling-step2-fight-xp-design-read.md d76a8c28.

## Related Code Areas
src/engine/combat_rewards.py; src/engine/combat.py.

## Assumptions / Open Questions
- Lane A's step 2 investigation (91155e42 §2, inspected on 078210b4b): `gold_multiplier` and `gold_eligible` are read nowhere in src outside combat_rewards.py, so no kill pays coin through them (EXCH-02, test_combat_matrix.py:86). The only live kill gold is the AOE `level x 5`. This ticket may become "remove the unread gold fields and move the AOE x5 to data".
- Which property gold should read (power band, or something else) is a design question. It waits on the owner's economy timing.

## Durable state, lifecycle and clocks
No new state. An area-attack kill no longer creates coin; every kill pays XP only. Two trace keys nobody read are gone from combat updates.

## Problem
The kill reward classification keyed on the victim's role (monster or hero), against "code reads no names". Nothing read its gold values or its two trace keys. The area attack also still created coin on a kill, which no other kill does.

## Approach
Delete `src/engine/combat_rewards.py` and its two trace keys. Delete the coin an area-attack kill created, for the target and for a splash victim (owner #1093 8025134361, item 3). Kill XP and looting the dead body's own coin are untouched.

## Revert Path
Revert the PR.

## Implementation Notes
- 2026-12-24 (rpg-planner), scope cut after a read by rpg-implementer-ubuntu-3 on main 99249d9f9 (inspected): the gold fields and `combat_rewards.py` have no reader that matters, so they are deleted. The area attack's `evolution_level * 5` (combat.py:471, :532) reads no role or kind name, and nothing in src or data proposes AOE_ATTACK. It is not re-keyed. Deleting it would bring forward the milestone 2 step in the owner's Q8(a) (#715 6937049127), so the owner is asked through the lead. Until the answer it stays as it is, and acceptance criterion 2 does not apply to it.
- The owner answered it in #1093 8025134361, item 3: delete it now.
- `src/engine/combat_rewards.py` and the `REWARD_SOURCE` / `REWARD_CATEGORY` trace keys are deleted. Nothing in `src`, `frontend`, the dashboard or `tools` read them.
- The area-attack coin (`evolution_level * 5`, target and splash victim) is deleted by the owner's decision #1093 8025134361, item 3, which changes Q8(a), #715 6937049127, for these two sites only. No kill creates coin now.
- New replay recordings no longer carry the two trace keys, so their bytes differ from older recordings of the same kill. The state does not: the per-tick state hashes are equal.

## Test Summary
- Real kernel, default flags, seed 42, 60 ticks, one staged goblin attack on an orc, against main 99249d9f9. Orc at 1 hp: it dies in tick 1 on both trees; killer XP 18 then 78, coin 5, same items, total coin 17012, one corpse; the 60 per-tick state hashes are identical. Orc at 25 hp: no kill, XP 0, hashes identical. The killer did not pick up the corpse's coin on either tree in 60 ticks.
- Area attack through the real tick (`test_A2_an_aoe_kill_of_the_target_and_of_a_splash_victim_pays_xp_and_creates_no_coin`, local and worker route): two level-1 kills pay 16 XP and the world's coin is unchanged. Control: the same test on main 99249d9f9 fails with coin +10 and the same 16 XP.
- 701 passed, 1 expected failure: combat, progression, event shaper, content matrix, trust boundary, legality, the mechanic scenarios and the ledger checks. All of `tests/architecture`: 402 passed.
- After merging main 4f5276267 and c5a1ed39c: 1077 passed across the same areas plus all of `tests/architecture` and `tests/integration/pipeline`.
- An independent review compared old and new `combat.py` on 4,000 random fights through the attack, skill and multi-attack paths: no difference except the two trace keys. It also put each deleted coin block back, and the new area test failed both times.
- The four gate rows naming the deleted file are removed with testing-planner's yes.

## Files Changed
`src/engine/combat.py`, `src/engine/combat_rewards.py` (deleted), `src/observability/event_shapers.py` (comment), `src/content/matrix.py` (text); five pages in `docs/mechanics/`; rows in three `docs/parity_ledger/` files; `tests/architecture/` rows removed; unit, integration and scenario tests in `tests/`.

## Completion Summary
No kill reads the victim's role and no kill creates coin. The unread reward classification is deleted. An ordinary kill ends in exactly the same state as on main.
