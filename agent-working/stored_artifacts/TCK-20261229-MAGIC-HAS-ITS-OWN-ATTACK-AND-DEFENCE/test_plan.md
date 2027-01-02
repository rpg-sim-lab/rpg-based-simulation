---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test Plan

## Unit
- Attack and defence of a blow by its sort: physical gives the stored attack and defence; magical gives 8 + 0.5 a point of intelligence and 2 + 0.3 a point of spirit. A beginner's fireball does 15 to an ordinary body.
- 50 more strength and a sword change the magic attack by nothing; plate armour and 50 more vitality change the magic defence by nothing.
- A class or a breakthrough that gives intelligence or spirit counts, in both functions, and gives the derived stats the same as before.
- Another amount in the table, and another first number in the blow settings, moves the damage without code.
- The choice: fireball against an armoured body, physical blow against a body with much spirit; a tie still goes to the plain blow, then the lower id.
- Wear: a magic blow wears neither side, a physical skill wears both as before.
- Load: an element on a physical row, an unknown element, a missing number in the blow settings each stop the load and name the file and row.
- Physical blows and skills: same damage as before over a grid of attack, defence and power.

## Scene
Real kernel through `run_scenario`, default flags. A human and a goblin mage, each with a fireball, against a guard in heavy armour. Controls: the same mage with 50 more strength and a sword (same fireball damage), and a guard with 30 spirit (more casts needed). Final result: who is down, after how many casts.

## Queued check
Unit tests, architecture, static, the integration tests of content and combat, the skill and blow scenes, and mypy on the changed files.
