---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN
artifact_type: test_plan
tags: []
date: 2026-12-25
phase: open
---

# Test plan

Real kernel, a townsperson and a wolf, helpers from `test_town_answers_an_attack.py`:

| case | expected |
|---|---|
| birth through `births`, then stage the body ADULT (life stage and age set on it); its own is attacked and reported | picks the same answer as a compiled body of that archetype (weight staged in the test) |
| control: same body, id removed | no answer |
| same body still CHILD | no answer (waiting) |

Unit: the newborn carries the species' id, not the mother's (a guard's child); role, occupation, gear, inventory and gold unchanged; a body without the id loads and weighs 0; a grown raider's child has the raider's role (two generations). Pins that move because a birth now writes one more property are named before the job.
