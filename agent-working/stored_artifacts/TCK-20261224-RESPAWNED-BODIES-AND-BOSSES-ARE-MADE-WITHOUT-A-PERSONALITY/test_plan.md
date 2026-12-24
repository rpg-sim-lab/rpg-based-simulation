---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY
artifact_type: test_plan
tags: [world, combat]
---

# TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY: test plan

Written at close (2026-12-24), after the code. It records what was done and found; it was not a plan reviewed before the work.

| criterion | proof |
|---|---|
| 1 seeded personality and action style | `tests/unit/world/test_spawned_bodies_have_a_personality.py` |
| 2 camp respawn through the kernel tick | `tests/mechanic_scenarios/test_camp_respawn_has_a_personality_through_the_real_tick.py` (goblin, wolf; other-seed control) |
| 3 a builder without a personality fails | same unit file |
| 4 a dropped field fails | `tests/unit/core/test_rebuilt_components_keep_every_field.py`; run against main's `state.py` it fails naming `territory_maturity` (q418) |

Executed: q418 on 058d03d10 (1952 passed, mypy clean, code-health red on a function length, since fixed). Not run locally: the wolf row, the `replace()` rebuild and the main merge; CI covers them.
