---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261215-THREE-UNOWNED-RPG-SLOW-REDS-GET-KNOWN-RED-ENTRIES
phase: done
date: 2026-12-15
tags: []
---

# TCK-20261215-THREE-UNOWNED-RPG-SLOW-REDS-GET-KNOWN-RED-ENTRIES

## Title
Three unowned RPG reds in main's Slow regression get 14-day known-red entries

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
rpg-planner triaged the three UNOWNED reds of main's Slow regression (runs 49218351126 on 0d1171961 and 49327295067 on 8701f6b36) and named a ticket and owner for each. testing-planner owns `tools/test_architecture/slow_known_reds.yaml`, so it adds the entries (regression_policy §13.6: unowned reds are triaged within one working day).

## Scope
Append three entries to `tools/test_architecture/slow_known_reds.yaml`, each `kind: broken`, `added_on: 2026-12-15`, `expires_on: 2026-12-29` (14 days):
1. `tests.integration.scenarios.test_entity_differentiation::test_bravery_quartile_combat_rate_2x`: TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT, owner rpg-implementer-2.
2. `tests.mechanic_scenarios.test_entity_death_authority_boundary::test_defeat_deaths_are_recorded_in_unscripted_corpus_play`: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN, owner rpg-planner.
3. `tests.unit.worldassembly.test_corpus_diversity::test_hero_guild_routing_seed42_1000t_cognition_grade_stability`: TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS, owner rpg-planner.

## Out of Scope
Fixing any of the three tests or their causes (the owning tickets do that). Changing thresholds, floors or anchors. Re-dating the existing perf/arena/5k entries (due by about 12-28).

## Acceptance Criteria
- AC1: the three exact test ids match one entry each, and no entry is shadowed by an earlier one.
- AC2: each entry names an existing ticket, its owner and rpg-planner's ruling in its note.
- AC3: `tests/unit/tools/test_slow_regression_report.py` (the file's lint) passes in CI.

## Related Tickets
TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT; TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN; TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS; TCK-20261001-SIMQ-GRADE-ANCHORS-RED-ON-MAIN-UNREPORTED (the known-reds mechanism).

## Related Docs
docs/plans/test_architecture/reference/regression_policy.md (§13.6).

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/slow_known_reds.yaml; tools/test_architecture/slow_regression_report.py.

## Assumptions / Open Questions
An entry only marks a red as owned; the run stays red in its report and nothing passes that failed, so this is not a gate loosening. rpg-planner gave the ruling for all three on 12-15. The other failing ids in those runs (perf movement/passive scaling, behavioral_5k) were already owned. The five grade drifts in 49218351126 were gone by 8701f6b36 (rpg-planner).

## Durable state, lifecycle and clocks
Each entry expires on 2026-12-29; after that date its red counts as EXPIRED and the run is red again, which forces a re-date, fix or delete.

## Problem
Main's Slow regression showed three failing tests with no known-red entry, so each night they were reported as UNOWNED, with no ticket or owner attached.

## Approach
Append three exact-id entries with rpg-planner's ruling as the note. The lint test's own checks were not run locally, because its conftest imports src; a stdlib YAML check (fields present, no shadowing, expiry after added_on) ran locally instead, and CI runs the lint.

## Revert Path
Revert the commit; the three reds go back to UNOWNED.

## Implementation Notes
Failing ids read by test id from the JUnit artifacts of runs 49218351126 and 49327295067.

## Test Summary
Local: a stdlib YAML check passed (9 entries, all fields present, none shadowed, expiry after added_on). CI: test_slow_regression_report.py.

## Files Changed
tools/test_architecture/slow_known_reds.yaml; this ticket.

## Completion Summary
Three entries added, expiring 2026-12-29.
