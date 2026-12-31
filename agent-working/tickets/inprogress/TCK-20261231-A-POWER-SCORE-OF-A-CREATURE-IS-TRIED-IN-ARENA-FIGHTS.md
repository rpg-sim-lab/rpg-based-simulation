---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS
phase: inprogress
date: 2026-12-31
tags: []
---

# TCK-20261231-A-POWER-SCORE-OF-A-CREATURE-IS-TRIED-IN-ARENA-FIGHTS

## Title
A power score of a creature is tried in arena fights

## Status
INPROGRESS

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
Run 1 built the arena, the bodies, the fit, the page and their tests. The 4,350 fights are not run yet.

**Staging** (all that differs from a fight in a world): walls on every other side of the two tiles; both bodies of the person kind with two hostile factions (a wild kind has no reason to strike its own, so the kind a sheet came from is used only for its level-ups); bravery 1.0; full health, readiness and stamina; start at dawn; no hazard, no food, no one else.

**What stays switched on during a fight:** wounds from hard blows (they lower attack, defence and largest health, and make the game derive the stats again); stamina and running out of breath; hunger and sleep debt; the calendar (night after 1200 ticks); natural healing and the other passive steps; the bodies' own decisions; experience and level-ups. A row is marked when a body leaves its tile, deals nothing over the last 200 ticks while alive, or levels up.

**Bodies:** level-1 numbers are the stat profiles commoner, wolf, goblin raider, orc brute and troll brute; levels 5 and 10 come from the game's level-up and apply code (seed 42). Raised bodies are built on goblin-1, orc-5 and troll-5. The base term moves with a raised number, so a re-derivation after a wound keeps it. Quickness comes only from agility, so that body gets more agility and a lower base graze term; its other final stats do not move.

## Test Summary
Light run of `tests/tools/test_power_score_fit.py`, `test_power_score_arena.py` and `test_tools_orphan_check.py`: 26 passed. Queued job q1335 on b5fcf53f62: tests passed (11 passed), trial run passed (20 fights, no marked row, 0.82 s a fight: all 4,350 fights about 59 minutes on one job, 36 with three seeds, before early stops), mypy named six type errors, fixed in the next commit. Queued job q1336 on 22a22f75da: mypy passed, tests passed (11 passed).

## Files Changed
- `tools/rpg_measure/power_score/`: `bodies.py`, `arena.py`, `fit.py`, `page.py`, `run_trial.py`, `run_part_one.py`, `run_part_two.py`, `read_lines.py`, `__init__.py`
- `tests/tools/test_power_score_fit.py`, `tests/tools/test_power_score_arena.py`

## Completion Summary
Not started.
