---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags, a hunt:** a hero with a hunt quest kills its quarry with `power_strike`. Final result: the quest stands one further, exactly one. Control: the same scene without the skill gives the same one. A second quarry of another kind gives none.
- **Real kernel, a surviving hit, two attackers:** a hero, and an orc given the skill: a skill blow a sturdy victim survives leaves one `COMBAT_LOSS` event for it, as the plain blow does. Control: a rejected skill leaves none.
- **Real kernel, the kill ends the task:** on the tick of a skill kill the killer's task is empty and it holds its tile, as after a plain kill.
- **Betrayal:** a skill blow on one of the body's own side does to standing and bonds exactly what the plain blow does. Control: the same blow on an enemy does nothing of it.
- **A held skill whose target is gone:** the target steps out of reach, or is already down, before the swing lands: the hold ends as for a plain blow, and nothing is struck.
- **A plain blow is untouched:** the result and the update of a plain blow equal a table taken from main before the change (hit, kill, dodge or refusal as they exist, with weapon and wound).
- **The record:** the review record of that fight has a mark with `skills: ["power_strike"]`, and a mark without the key for a plain blow.
- **Unit:** two blows on one victim in one tick, one plain and one skilled, keep their own `skill_id` after the merge. The defeat count is one after a skill kill, none after a survived one.
- **Lists that move:** `tests/unit/observability` (mark shape), `tests/unit/combat`, `tests/unit/actions`, `tests/mechanic_scenarios`.
- **Checks:** those four, `tests/unit/quest`, `tests/unit/tools`, `tests/architecture`; mypy on every changed file.
