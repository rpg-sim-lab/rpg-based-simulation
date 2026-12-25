---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER
phase: done
date: 2026-12-15
tags: [combat]
---

# TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER

## Title
In rain, storm, snow or blizzard a melee attacker standing next to its target is OUT_OF_RANGE, because weather scales range 1 below 1

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 5; src 5-20; layers 2

## Request Summary
Found by rpg-implementer while implementing TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN. rpg-planner read main b18564299 (inspected only): `src/engine/legality.py` `verify_attack_legality` computes `effective_range = attacker.combat.range * weather_mults["perception"]` (`src/world/environment.py`: RAIN/STORM/SNOW/BLIZZARD give values below 1) and returns OUT_OF_RANGE when `dist > effective_range`. Melee range 1 x 0.9 makes adjacent (dist 1) illegal. The held-pursuit P1 makes pursuit completion and the wake share this predicate, so they inherit it. The defect is latent: lane A found no writer of region weather in src or data. It shows only once weather is set.

## Scope
1. Decide what weather does to melee reach. Bad weather is a perception and ranged penalty: it should never make an adjacent body unreachable. A general rule, for example apply the multiplier only to reach beyond adjacency, or floor effective range at 1. No weather-specific or melee-specific exception beyond what the rule states (owner #1093 7651419538).
2. Unit tests: adjacent melee is legal in every weather; ranged reach shrinks as before.
3. ch02 range/weather wording, a parity ledger row in combat_movement.yaml, and a divergence line if the behaviour changes.

## Out of Scope
- Writing region weather (no writer exists; separate world work).
- Weather multiplier values.

## Acceptance Criteria
- An adjacent melee attack is legal in all weather states. Ranged effective range is unchanged.
- Pursuit completion and the wake (the shared predicate from the held-pursuit P1) agree with legality in all weather states.
- All three uses agree at distance 1 in RAIN/STORM/BLIZZARD: legality, pursuit completion (`src/engine/candidate_selector.py` reach check, ~L170-171) and the decision-32 wake (its reach<=1.5 orthogonal branch, which wakes today while the other two say not in reach). A test covers range 1, STORM, offset (1,0); `tests/unit/engine/test_held_pursuit_redecided.py` ~L196-197 is the gap.

## Related Tickets
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (introduces the shared reach predicate)

## Related Docs
- docs/mechanics/02_combat_laws.md (range validity)
- docs/parity_ledger/combat_movement.yaml

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/legality.py (verify_attack_legality, range validity)
- src/world/environment.py (get_weather_multipliers)

## Assumptions / Open Questions
- Fresh-eyes finding 2 on PR #1139 (rpg-planner triage, 2026-12-15): the wake and completion/legality disagree at distance 1 in bad weather, because the wake's reach<=1.5 branch does not apply the weather multiplier. Same root cause as this ticket, so it rides here, not a new ticket.
- Pickup after the held-pursuit P1 merges, and after M1 unless the lead ranks it in (no todo pickups until M1, owner 7609112756). It is latent, so no M1 gate depends on it.

## Durable state, lifecycle and clocks
N/A: a pure legality computation.

## Problem
A weather penalty meant for sight and ranged reach makes adjacent melee illegal.

## Approach
`LegalityServiceV2.effective_attack_range`, the one reach that legality, the pursuit's end and the wake read, never drops below adjacency (rpg-planner's ruling).

Covers: every body with a range of 1 or more, in every weather; no weather or weapon is named in the rule.

## Revert Path
One commit in legality.py plus tests and docs.

## Implementation Notes
The effective range is `max(range x perception factor, min(range, 1))`. Ranged reach shrinks as before. Nothing writes region weather yet, so no world changes today. The parity row and the divergence line wait for the milestone (rpg-planner). `candidate_selector.py` is unchanged: it reads the same function.

## Test Summary
`tests/mechanic_scenarios/test_bad_weather_keeps_an_adjacent_body_in_reach.py` (real kernel, default flags; control: the same fight in clear weather): a goblin and an orc adjacent in a storm strike each other; a body with range 4 loses its shot at 3 tiles in a storm. `tests/unit/engine/test_weather_reach_floor.py`: five weathers, range 1 and 6. Without the fix the adjacent scenario and three weather rows fail. Architecture, engine, combat and mechanic-scenario tests without slow: 3584 passed.

## Files Changed
src/engine/legality.py; docs/mechanics/02_combat_laws.md; the two tests above.

## Completion Summary
Weather shortens only the reach beyond adjacency. No world changes today: nothing writes region weather.

