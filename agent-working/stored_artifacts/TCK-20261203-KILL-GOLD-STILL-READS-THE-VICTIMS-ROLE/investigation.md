---
status: historical
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: done
date: 2026-12-24
tags: [progression]
---

# investigation — TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

All read on main 99249d9f9 unless said otherwise.

1. **The only live mint is the area attack.** `combat.py:471` (primary target) and `:532` (splash victim) pay `evolution_level * 5` as a `KILL_REWARD` transfer from `COMBAT`. `conservation.py::_reward_result` adds that coin to the killer and debits nobody.
2. **Nothing in `src/` proposes `AOE_ATTACK`.** The only mentions are the router branch (`action_router.py:122`) and its handler (`domain/aoe_actions.py`). No producer was found by searching the action strings and every "aoe", "area_attack" and "splash" in `src/`, `data/` and `config/`. `tactical.py:759` builds `SKILL`, which is single target. So this coin is reached only by tests or by a scenario that submits the action itself. This is a code search, not a run.
3. **The mint looks like a leftover.**
   - Owner decision 38 (2026-10-09, memo row 38): a kill reward comes from a payer; loot is what the body carried.
   - `economy-exchange.md:186` (EXCH-02): "kill gold is no longer minted".
   - TCK-20261009-MINTED-KILL-AND-QUEST-COIN-IS-PAID-BY-A-PAYER-EXCH-02-B is done, and its scope says "Remove kill gold in combat". The area attack was not changed.
   - Against that, owner Q8(a) (2026-11-17, #715 6937049127) is later: "XP and gold keyed to the defeated body's power band and level now; minted gold retires in M2". The designer's ruling of 12-17 follows it.
   - `test_total_coin_is_conserved.py` cannot see this mint, since no area attack happens in its runs.
4. **`gold_multiplier` and `gold_eligible`** are read only by `test_combat_rewards.py`.
5. **Removing the two gold fields removes no gate row.** The rows are for `_CLASSIFICATIONS` (keyed on `EntityRole.HERO` and `MONSTER`) and for the `is_hostile_compat` call. Both also feed the kill trace's `REWARD_CATEGORY` and `REWARD_SOURCE`.
   - No code in `src/`, `frontend/`, `tools/` or `dashboard-frontend/` reads those two keys; `event_shapers.py:63` only names them in a comment. Two test files read them.
   - The parent ticket (TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES) says HERO_KILL is removed under this ticket.
6. **The level does not drive the band.** The band is a fixed value of the species in `species.yaml`. At seed 42, every living body in three compiled worlds starts at level 1.
