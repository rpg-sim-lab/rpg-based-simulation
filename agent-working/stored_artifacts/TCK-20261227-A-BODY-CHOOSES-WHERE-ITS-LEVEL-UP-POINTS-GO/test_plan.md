---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO
date: 2026-12-28
tags: [cognition]
---

# Test plan

**Unit** (`tests/unit/progression/test_level_up_growth.py`, `tests/unit/progression/test_progression_settings_in_data.py`):
1. Control: taste, kind, fights, wounds and chance at 0 give today's formula, floor(5 x (1 + 0.6 x (2b - 1)) + 0.5), at 1,001 bravery values over five levels, from 5 and 5, before aptitude; small wits give 5 and 5.
2. The same body and seed give the same points twice and after a rebuild; the taste is the same at every level; another seed or another body id gives another taste for most of 50 ids. Worlds 44 and 46 do not swap the two tastes. The attributes' fixed numbers are pinned.
3. Each reason alone moves points the stated way; with its number at 0 it moves none.
4. Small wits: bravery, fights and wounds change nothing; the kind's word does.
5. An attribute at more than three times the other gets fewer points than without the height rule.
6. Totals are always the open gains + 2 endurance per level, for 1, 3 and 5 levels at once; five at once equals five one by one with aptitude 1 and the same memories.
7. Another total (gains 8, 7 and 2): 15 placed, endurance 2, no code change. Weights 5 and 5 with 13 points: 13 placed. A third open attribute that has no gain today (agility) works through the evolution step, up to the body's own update.
7b. An own attribute of 0 raises nothing.
8. Reasons: at most two, each agrees with where most points went, "kind" when none is strong; chance never named.
9. Schema: each missing key, unknown attribute, wrong band and out-of-range number is refused. Every real species' word for an open attribute is known.
10. No other stream moves: the draws of the other domains for a fixed seed, tick and id are unchanged.

**Scene, real kernel, default flags** (`tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py`, with `run_with_control`): the same body with the same id gains a level in the run.
- A human who won its remembered fights easily against the same human who nearly died in them: strength against vitality, by the final attributes, and the event names fights. Choose a bravery of 0.5 so that the difference is the life's.
- A wolf in the same two arms: the same points in both (small wits).
- Two wolves with different ids: print and assert that their points differ for the chosen ids (taste).

**Related, by the queued check:** tests naming the choice, `LevelGrowth`, `progression_settings`, `level_up`, `Domain` or the attribute catalog; tests/unit/progression, tests/unit/content, tests/unit/core, tests/unit/engine, tests/unit/observability, tests/mechanic_scenarios, tests/simulation_quality, tests/architecture. The planner runs the slow tests of the touched areas.
