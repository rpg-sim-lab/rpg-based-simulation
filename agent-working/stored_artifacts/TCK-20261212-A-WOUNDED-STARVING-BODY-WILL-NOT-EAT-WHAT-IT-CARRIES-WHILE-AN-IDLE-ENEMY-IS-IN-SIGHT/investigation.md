---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT
artifact_type: investigation
date: 2026-12-12
tags: []
---

*Written during implementation, after the source edit and before any test run.*

# Investigation

- Cause (from the ticket; executed there by a per-tick probe): `eat_carried_update` returns nothing while `in_danger` holds, and WOUNDED makes every hostile in view a present threat, however far and however still.
- Sites (inspected): the two in-place eating steps in `src/engine/tactical_rest.py`. The hunger project's own arrival at a carcass (`tactical_avoid.eat_at_hunger_corpse`) has no danger test, so nothing to change there.
- Reused predicate: `need_yields` (`src/engine/tactical_threat.py`), which already carries divergence 2.207 past the starving line.
