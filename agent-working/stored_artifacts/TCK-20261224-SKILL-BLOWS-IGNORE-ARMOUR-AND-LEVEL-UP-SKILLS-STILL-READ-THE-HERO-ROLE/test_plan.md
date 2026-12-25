---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-SKILL-BLOWS-IGNORE-ARMOUR-AND-LEVEL-UP-SKILLS-STILL-READ-THE-HERO-ROLE
artifact_type: test_plan
tags: [combat, progression]
---

# Test plan (PR A)
Unit: skill blow mitigation (armoured, unarmoured, tactical multiplier, kill), splash mitigation, `active_skill` for every registry entry, passive-only picker. Kernel: the scenario in plan.md with its two controls. Re-run: `tests/unit/combat`, skill and aoe tests naming `combat.py`, `skill_actions.py`, `skills.py`, `tactical.py`; mechanic scenarios. Host runs through the queue.
