---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 (2026-12-29); nothing run.

- The registry is in `src/core/skills.py`: `power_strike` (blow, 1.5, cost 10, rest 3), `HEAVY_STRIKE` (2.0, 15, 4), `fireball` (magical, 2.0, 25, 5), `swift_reflexes` (passive, 0.1); reach 1 for all.
- Five modules in `src` read a row: the tactical choice, the held blow, the skill action, the uncalled legality check and the level-up math. No tool does. The API returns an empty skill list.
- The level-up math adds evasion only behind the literal id `swift_reflexes`; any other passive would do nothing.
- Unlocks (level 2, 5, 10) are already in the progression settings and are given to heroes only. Nothing gives `HEAVY_STRIKE`. An unlock naming no skill is accepted today and then skipped.
- Skill profiles: 11 rows, 17 different skill names, one of them real. Only the profile's id reaches a body (its `skill_profile_id` property, part of the saved state); no code reads the list.
- Closest pattern for a keyed table: the body states. A settings record that is rebuilt on each call is the wrong model for a hot path.
- Six test files name the registry; no test replaces it. One test injects an unlock for a made-up skill through a proxy catalog: a check in the loader does not see it, so the test stands.
- Side finding: training writes a skill id into the recipe list and never into the learned skills.
