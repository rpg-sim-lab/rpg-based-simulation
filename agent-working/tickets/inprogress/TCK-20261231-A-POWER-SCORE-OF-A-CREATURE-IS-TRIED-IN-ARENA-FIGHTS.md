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
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
