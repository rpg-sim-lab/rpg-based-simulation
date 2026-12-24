---
status: historical
layer: combat
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE
phase: done
date: 2026-12-24
tags: [progression]
---

# plan — TCK-20261203-KILL-GOLD-STILL-READS-THE-VICTIMS-ROLE

## Rulings (2026-12-24)
- **Decision 1, rpg-planner through rpg-planner-ubuntu: neither option.** The area-attack coin (`evolution_level * 5`, two sites in `combat.py`) stays exactly as it is. It reads no role or kind name, so acceptance 1 holds without touching it. **Then the owner said yes to deleting it now** (#1093 8025134361, item 3; read by this seat). That changes Q8(a), #715 6937049127, for these two sites only. Both whole transfers are deleted, so an area kill pays XP and no empty KILL_REWARD remains.
- **Decision 2, rpg-planner-ubuntu: delete the service** and its two trace keys. 
- Acceptance 2 ("the values live in data") is met by removal: no kill-gold value is left.

The two decisions below are kept as they were sent.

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

## Steps
1. Delete `src/engine/combat_rewards.py`, its three call sites in `combat.py` and its two test files.
2. Drop the module from the import and loop of `test_retired_rebirth_surface_is_absent` (approved); correct two texts in `test_relation_combat_integration.py`.
3. Docs that describe current behaviour: Bible ch02 "Kill Rewards", the damage formula, attribute progression and content usage contracts.
4. Parity: COMB-280, whose cited test and symbol go, and the passages in COMB-294, PROG-064, SUB-384 and the tactical-modifier row that describe the service as live.
5. Gate rows by testing-planner: `name_switch_allowlist.yaml` (two entries), `faction_verdict_sites.yaml` (one), `test_legacy_enum_usage_boundaries.py:67`.

## Out of scope
XP. Which attacks pay coin (never widened). Whether anything should use the area attack at all.
