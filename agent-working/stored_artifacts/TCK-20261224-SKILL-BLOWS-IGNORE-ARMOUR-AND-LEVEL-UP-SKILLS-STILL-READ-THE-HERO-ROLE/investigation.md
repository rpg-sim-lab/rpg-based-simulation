---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
artifact_type: investigation
tags: [combat, progression]
---

# Investigation: PR A, skill blows and the picker (main 0134bfe66; code and content read, nothing run)

## Where defence is applied
- `CombatResolutionSystem.calculate_damage` (`src/engine/combat.py`): `int(a*a / (a + d*2 + 1))`, at least 1. `resolve_attack`, `resolve_multi_attack` and the area attack's primary target call it.
- The first two multiply `a` and `d` by `_get_tactical_multipliers` (ch02 section 2: high ground, flank, surrounded, cover, frozen, exhaustion, bond).
- `resolve_skill_usage` takes the scaled number and subtracts it from hp: no defence, no multiplier.
- Splash (`resolve_aoe_attack`) deals `atk // 2` flat. No code issues `AOE_ATTACK` and `SkillDefinition` has no splash radius, so splash does not happen in a run today.

## Skills
- `calculate_skill_damage`, physical: `base_atk + strength * 0.8 * power`. `base_atk` already holds `strength * 0.5` after a stat recompute (`progression/leveling.py`), so strength counts twice.
- Only hero-role bodies gain skills, by level: 2 power_strike, 5 swift_reflexes (passive), 10 fireball (`engine/evolution.py`, `progression_settings.yaml`). Nobody has one at world start. HEAVY_STRIKE is granted nowhere.
- The picker (`tactical.py`, with `pick_highest_power_skill`) has no kind filter: a body with only swift_reflexes would strike with power 0.1.
- `judge_power` reads `atk + def + max_hp` weights (`domains/combat_engagement/power.py`); no skill.
- One physical `def_stat` only; there is no magic defence.

## Use today (existing outputs only; search of rpg-measure partial)
Ten worlds hold 3 heroes each. `rpg-measure/reflex-inventory/equality_run_v2.log` (seed 42, 5000 ticks, 2026-12-10), decisions, not landed blows:
crowded_frontier 1 skill against 129 plain attacks; urban_political 1 against 107; frontier_living_world (no heroes) 0 against 122.

## Scored brain overlap (`rpg-scored-brain-switch`)
Its diff rewrites `tactical.py` but leaves the picker loop and `pick_highest_power_skill` as they are; it edits `power_judgement.py` and ch02.
