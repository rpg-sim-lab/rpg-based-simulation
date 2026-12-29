---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-ATTACK-AND-DEFENCE-HOLD-FRACTIONS
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test Plan

## Units
- Attribute terms: strength 5, 6, 7 give 2.5, 3.0, 3.5; vitality 5 to 9 give 1.5 to 2.7.
- For every stat profile in content and every whole vitality and strength from 1 to 99: spawned value equals the value after a derivation, exactly.
- Both homes give a float, also for a whole value; the hashed text of a spawned body and of the same body derived once is the same.
- Gear, trait, wound and class growth on top: exact sums.
- Damage is a whole number, at least 1; 3.9 becomes 3.
- The splash strikes with half the attack, 7.5 for 15.
- A save with whole numbers loads; its body strikes.
- The page shows 12.5 as 12.5 and 12.25 with one decimal.

## Scene
As in the plan: human and orc, strength 5 and 6, blows until the end. Control: strength 5.

## Folders
tests/unit/core, engine, progression, entities, world, worldassembly, worldbuilding, api, observability; then tests/mechanic_scenarios and tests/integration/content.
