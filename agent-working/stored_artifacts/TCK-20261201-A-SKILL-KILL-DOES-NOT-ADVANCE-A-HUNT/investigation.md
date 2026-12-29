---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and on the skills-into-data branch (b5c0417781). Nothing was run.

A plain blow and a skill blow go through two copies of the same steps. The copies have drifted:

| What a blow should do | Plain blow | Skill blow |
|---|---|---|
| Damage formula, modifiers, wound, kill reward, fight record, fight memory | yes | yes |
| A kill advances a hunt quest (`QuestResolutionSystem.evaluate_combat_victory`) | yes, `CombatActions.execute_attack` | **no** |
| A kill is counted as a defeat by that enemy (`SocialUpdate.combat_loss_delta`) | yes, `resolve_attack` | **no**, `resolve_skill_usage` |
| A hit on a group mate counts as betrayal | yes | **no** |
| A hit the victim survives leaves a `COMBAT_LOSS` world event | yes, `_combat_loss_events` | **no**: the caller asks for the action `ATTACK` |
| A killing blow ends the task in the same tick | yes, `_killing_blow` | **no**: same test |
| A target out of range or already down ends the held task at once | yes, `_ENDS_HELD_REASONS_BY_ACTION` | **no** row for `SKILL`: the brain wakes a tick later through `swing_is_over` |
| The defender's armour wears | **no** (own ticket, `TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR`) | yes |
| Stamina | 5 fixed | the skill's cost |

- The review record's fight mark comes from `tick_facts.attacks`, which reads the merged combat update: attacker, victim, hit or kill, damage. No skill name reaches it.
- `FightBlow` is the per-tick record of one landed blow. It sits on the defender's combat update, is joined on merge, and is never stored: `FightRecordPatch` writes the durable record from its fields. So a skill id on it costs no saved state.
- Today only heroes have skills. After the natural strikes every wolf and orc uses them, so each gap above becomes common.
