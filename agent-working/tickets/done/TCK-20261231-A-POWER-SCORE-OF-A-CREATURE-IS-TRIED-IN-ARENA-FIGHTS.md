---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
phase: done
date: 2026-12-31
tags: []
---

# TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS

## Title
A power score of a creature is tried in arena fights

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Owner, #1093 8247841166 and 8247961335: one number that says how strong a creature is in a fight, tried first in a small test. Two bodies fight on a small open field with the game's own fight code; a formula is fitted to the results and checked on bodies it has not seen.

## Scope
1. A tool that lets about 30 bodies fight each other in pairs, both sides swapped, several seeds, through the real kernel, and writes a fight table.
2. A tool that fits the product formula and the plain sum to that table and checks both, beside today's `true_power`, on bodies kept aside.
3. One page of results for rpg-designer, who chooses the next step.

## Out of Scope
Bodies that think, flee or move; magic, skills and special effects; groups; the score in the daily report; any change of a creature's stats or of the fight rules.

## Acceptance Criteria
- The blows, the readiness and the grazes come from the real kernel; the tool contains no damage formula of its own.
- The formula reads final stats only, each effect once: no level, kind, class or attribute. Nothing in `src` reads the score.
- What stays switched on during a fight besides the fight itself is listed on the page.
- One fifth of the bodies is kept aside before the fit; the page gives the wrong winners of all three scores on fights that contain them, by size of the gap.
- The same command gives the same table twice.

## Related Tickets
- TCK-20261122-AN-ARENA-OF-PREDATORS-AND-PREY-SHOWS-HOW-ATTACKED-BODIES-REACT (another question: how attacked bodies react)

## Related Docs
docs/mechanics/02_combat_laws.md; docs/mechanics/04_strategic_cognition.md section 13.2

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS/

## Related Code Areas
tools/rpg_measure

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
None: a tool, no state of the game.

## Problem
Nobody can say from a creature's final stats which of two would win. Today's power number is a plain sum with guessed weights and was never checked against fights.

## Approach
Real fights between known bodies, then the simplest formula that predicts them, then a check on unseen bodies.

## Revert Path
Revert the PR; nothing in the game uses the tool.

## Implementation Notes
Run 1 built the arena, the bodies, the fit, the page and their tests. The fights ran later as jobs q1337 and q1338 (2,466 fights: pairs that were one-sided stopped early).

**Staging** (all that differs from a fight in a world): walls on every other side of the two tiles; both bodies of the person kind with two hostile factions (a wild kind has no reason to strike its own, so the kind a sheet came from is used only for its level-ups); bravery 1.0; full health, readiness and stamina; start at dawn; no hazard, no food, no one else.

**What stays switched on during a fight:** wounds from hard blows (they lower attack, defence and largest health, and make the game derive the stats again); stamina and running out of breath; hunger and sleep debt; the calendar (night after 1200 ticks); natural healing and the other passive steps; the bodies' own decisions; experience and level-ups. A row is marked when a body leaves its tile, deals nothing over the last 200 ticks while alive, or levels up.

**Bodies:** level-1 numbers are the stat profiles commoner, wolf, goblin raider, orc brute and troll brute; levels 5 and 10 come from the game's level-up and apply code (seed 42). Raised bodies are built on goblin-1, orc-5 and troll-5. The base term moves with a raised number, so a re-derivation after a wound keeps it. Quickness comes only from agility, so that body gets more agility and a lower base graze term; its other final stats do not move.

## Test Summary
Two full runs in the real game (jobs q1337 and q1338, commit b5fcf53f62): 2,466 fights of 435 pairs, no draw, no marked row. The last check of the finished tool is job q1352 (fit, arena and orphan tests, mypy).

## Files Changed
- tests/tools/test_power_score_arena.py
- tests/tools/test_power_score_fit.py
- tools/rpg_measure/power_score/__init__.py
- tools/rpg_measure/power_score/arena.py
- tools/rpg_measure/power_score/bodies.py
- tools/rpg_measure/power_score/first_test_result.yaml
- tools/rpg_measure/power_score/fit.py
- tools/rpg_measure/power_score/page.py
- tools/rpg_measure/power_score/read_lines.py
- tools/rpg_measure/power_score/run_part_one.py
- tools/rpg_measure/power_score/run_part_two.py
- tools/rpg_measure/power_score/run_trial.py

## Completion Summary
The product score names the wrong winner in 1.8 of 100 fights with bodies it never saw; today's `true_power` in 6.1 and the plain sum in 6.2. More than a fifth apart: none wrong (goal at most 10), which is also true of the other two formulas, so this goal does not tell them apart. Near-equal bodies: the higher score won 70 of 100 (goal 40 to 60) on 90 fights of 9 pairs only, 80 of them in the fit; not settled, it goes with the next run (rpg-designer). No circles. 413 of 435 pairs always had the same winner: fights are very decided. In close fights the place decides: of 1,233 seeds fought from both places, 64 changed their winner with the place, and 60 of those went to the body on the right, which also has the higher id. Both places are fought equally often, so the weights are not tilted. The likely cause is that this body thinks first and so strikes first; not traced. The next run must part place and id. Weights, scale and limits are kept in `tools/rpg_measure/power_score/first_test_result.yaml`. Nothing in the game reads the score. rpg-designer accepted the result; a next step is a ticket of its own.
