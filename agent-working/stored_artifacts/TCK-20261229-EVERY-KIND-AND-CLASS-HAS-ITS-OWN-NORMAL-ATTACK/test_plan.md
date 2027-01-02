---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK
artifact_type: test_plan
date: 2026-12-29
tags: []
---

# Test plan

- **Real kernel, default flags:** wolf, troll and bandit scout through the production paths, each against the same guard. Final result: three attack names in the attack rows, the ticks between blows ordered bandit, wolf, troll, and the troll's blow the hardest. Control: the same three with only basic attacks strike at equal intervals (as far as their agility is equal; the scene gives all three the same).
- **Dagger:** the scout has it in the hand before his first blow; after it breaks: fists, basic pace.
- **Troll and a walking guard:** the blow begun lands although the guard has walked on.
- **Table test over the shipped rows:** damage over time against defence 0, 4 and 9 within 0.9 to 1.25 of the basic blow, unrounded. Control: strength 1.4 with pace 1.0 fails it.
- **Basic on purpose:** worker, merchant, smith, healer and small plant eater strike as before.
- **Checks:** `tests/unit/content`, `tests/unit/combat`, `tests/unit/entities`, `tests/integration/content`, `tests/mechanic_scenarios`, `tests/architecture`.
