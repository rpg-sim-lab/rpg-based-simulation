---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: inprogress
date: 2026-12-24
tags: [progression]
---

# plan — TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

Sent to rpg-planner-ubuntu before any code. Two decisions are open; see `investigation.md` for the evidence.

## Decision 1: does an area-attack kill still mint coin?

**Option A, as dispatched: keep the mint and read band and level.**

    gold = round_half_up(kill_gold_base x band_weight[victim band] x victim level)

- `kill_gold_base: 5` is a new key in `progression_settings.yaml`. `band_weight` is the existing map (small 1.0, medium 1.5, large 2.25). An undeclared band counts as 1.
- One function, `kill_gold(victim)`, beside `kill_xp` in `src/progression/combat_xp.py`. Both sites call it. Base 0 pays nothing and emits no gold transfer.
- **The level is paid once.** It appears as one factor. The band is a constant of the species, so it does not grow with level. The function does not read attack, health or any other value that grows with level, and it does not read the killer, so XP's level ratio stays out.

| victim | band | level | old | new |
|---|---|---|---|---|
| goblin | small | 1 | 5 | 5 |
| goblin | small | 10 | 50 | 50 |
| human | medium | 1 | 5 | 8 |
| human | medium | 5 | 25 | 38 |
| orc | large | 1 | 5 | 11 |
| troll | large | 10 | 50 | 113 |

Small kinds keep their old gold; medium pays 1.5 times and large 2.25 times. This raises a mint that is due to retire.

**Option B, recommended: delete the mint.** An area-attack kill pays XP only, as every other kill does, and the body's own coin is looted.
- It finishes what EXCH-02-B set out to do and matches decision 38. It adds no data key, and one rule covers every kill.
- In play nothing changes today, because nothing proposes an area attack.
- It brings forward Q8(a)'s "minted gold retires in M2" and drops the designer's 12-17 gold ruling, so it needs a word from rpg-designer or the owner. I do not take it on my own.

## Decision 2: the reward classification

**Recommended: delete `src/engine/combat_rewards.py` and the `REWARD_CATEGORY` / `REWARD_SOURCE` trace keys.** Without the gold fields it only writes two trace keys nobody reads, using a role read and a faction read. The narrow alternative removes the two fields only; then no gate row disappears and acceptance 3 is not met.

## Steps after the ruling
1. Code: the chosen option in `combat.py`. For A, also the settings record, schema, yaml and `matrix.py` text.
2. `combat_rewards.py` as ruled, with its three call sites in `combat.py`.
3. Docs: Bible ch02 "Kill Rewards", `damage_formula_contract.md` step 6 and "AoE Splash". For A, the yaml comment.
4. Parity: only COMB-280 (P0), because deleting the service removes the symbol and the test file it cites. Everything else waits for the milestone pass.
5. Gate rows, to testing-planner if the service goes: `name_switch_allowlist.yaml` (`_CLASSIFICATIONS`, `EntityRole.MONSTER` and `EntityRole.HERO`) and `faction_verdict_sites.yaml` (`classify_defeated_target`). `test_legacy_enum_usage_boundaries.py:67` also lists the file.

## Out of scope
XP. Which attacks pay coin (never widened). Whether anything should use the area attack at all.
