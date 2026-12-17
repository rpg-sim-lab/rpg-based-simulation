---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261217-NIGHT-SEARCH-UTILITY-FACTOR-BECOMES-A-SHARED-DAY-NIGHT-SCORE-FACTOR
phase: open
date: 2026-12-17
tags: [cognition, architecture]
---

# TCK-20261217-NIGHT-SEARCH-UTILITY-FACTOR-BECOMES-A-SHARED-DAY-NIGHT-SCORE-FACTOR

## Title
The hunger scorer's night-search factor becomes part of one shared day/night score factor instead of an `if step.night` branch

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 4; src 20-80; layers 1

## Request Summary
The name-switch probe (PR #1160, TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES) found `src/ai/goals/scorers.py::_hunger_without_open_way` scaling the escalation by `perception_settings().search_night_utility_factor` under `if step.night:`. rpg-planner ruled the allowlist row M1 baseline debt (#1160 comment 7801800580, row 5); testing-planner asked that the row cite an open ticket that retires it (#1160 comment 7801806823, blocking 1). This is that ticket. Filed by rpg-planner 2026-12-17. Cognition milestone work: not picked up before M1 closes (#1093 7609112756).

## Scope
1. Replace the `if step.night:` branch with a time-of-day factor on the score that is always applied (factor 1 by day), from the same shared day/night score factor the activity-period work uses (owner #1093 7651559173; intentional divergence 2.267).
2. The factor value stays in data (`search_night_utility_factor` or its successor in the shared table).
3. Remove the `context:night` allowlist row for `_hunger_without_open_way` in the name-switch probe's allowlist in the same PR.

## Out of Scope
- Changing the factor's value or the night search's reach (owner-allowed, #1093 7607115406).
- Other per-case night logic in sight (`PerceptionGate.can_perceive`, `known_places.search_probe`): physical limits, confirmed rows.

## Acceptance Criteria
- No `if night` branch in the hunger scorer; the score at night equals today's value for the same inputs (unit test day and night).
- State hash unchanged on the gate worlds, or any change explained and accepted.
- The probe allowlist row is gone and the probe stays green.

## Related Tickets
TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES (PR #1160); TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE; cognition milestone scored-proposal tickets (#1093 7651336050).
overlap scan: 1 hit, none duplicate (TCK-20261217-WEATHER-MULTIPLIERS-MOVE-TO-ONE-DATA-TABLE is its sibling from the same #1160 ruling, a different branch).

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.267; docs/world_rules/design_principles.md (P3).

## Related Stored Artifacts
None yet.

## Related Code Areas
src/ai/goals/scorers.py; src/content/perception_settings.py (search_night_utility_factor); tests/architecture/name_switch_allowlist.yaml.

## Assumptions / Open Questions
- The shape of the shared day/night factor comes from the cognition milestone's design; this ticket may land inside that work.

## Durable state, lifecycle and clocks
No durable state. Reads the world clock through the existing time-of-day helper.

## Problem
A day/night difference in action selection is written as a branch, not a factor (owner #1093 7651559173).

## Approach
Fold the night scaling into one always-applied time-of-day factor shared by the scorers.

## Revert Path
Revert the PR; the branch and its allowlist row come back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
