---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261217-WEATHER-MULTIPLIERS-MOVE-TO-ONE-DATA-TABLE
phase: open
date: 2026-12-17
tags: [world, architecture]
---

# TCK-20261217-WEATHER-MULTIPLIERS-MOVE-TO-ONE-DATA-TABLE

## Title
Weather-to-multiplier numbers move out of an if/elif chain in code into one data table

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R2

## Estimate
files 5; src 20-60; layers 1

## Request Summary
The name-switch probe (PR #1160) found `src/world/environment.py::EnvironmentService.get_weather_multipliers` branching once per weather value (STORM, RAIN, SNOW, BLIZZARD) with the numbers in code. rpg-planner ruled the four `context:weather` allowlist rows baseline debt only (#1160 comment 7801800580, row 6): it breaks P3 (no per-case branches) and P7 (settings in data; #715 6997644382). testing-planner asked that the rows cite an open ticket that retires them (#1160 comment 7801806823). This is that ticket. Filed by rpg-planner 2026-12-17. After M1 (#1093 7609112756).

## Scope
1. One data table maps each weather value to its multipliers (perception, evasion, move_speed, stamina_drain), with a default row for clear weather; `get_weather_multipliers` becomes one lookup.
2. Same numbers as today: a pure move.
3. Remove the four `context:weather` rows from the name-switch probe allowlist in the same PR.

## Out of Scope
- What weather does to melee reach: TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER.
- Whether perception reads the weather multiplier: TCK-20261117-WEATHER-PERCEPTION-MULTIPLIER-HAS-NO-READER.
- A writer of region weather (none exists today, so the change is latent at runtime).

## Acceptance Criteria
- No per-weather branch in `environment.py`; values load from data and a unit test checks each weather row returns today's numbers.
- An unknown weather value has a defined result (default row or a load-time error), tested.
- The probe allowlist rows are gone and the probe stays green; state hash unchanged on the gate worlds.

## Related Tickets
TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES (PR #1160); TCK-20261215-ADJACENT-MELEE-IS-OUT-OF-RANGE-IN-BAD-WEATHER; TCK-20261117-WEATHER-PERCEPTION-MULTIPLIER-HAS-NO-READER.
overlap scan: 1 hit, none duplicate (TCK-20261217-NIGHT-SEARCH-UTILITY-FACTOR-BECOMES-A-SHARED-DAY-NIGHT-SCORE-FACTOR is its sibling from the same #1160 ruling, a different branch).

## Related Docs
docs/world/ecology_and_calamity_contract.md (Environment); docs/world_rules/space-environment/environment.md (ENV-04); docs/world_rules/design_principles.md (P3, P7).

## Related Stored Artifacts
None yet.

## Related Code Areas
src/world/environment.py; data/ (new weather table); tests/architecture/name_switch_allowlist.yaml.

## Assumptions / Open Questions
- Where the table lives (an existing world settings file or a new one) is decided at plan.

## Durable state, lifecycle and clocks
No durable state; a static data table loaded with world settings.

## Problem
Weather effects are hard-coded per value in src, against P3 and P7.

## Approach
Move the numbers to one data table read by a single lookup.

## Revert Path
Revert the PR; the code table comes back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
