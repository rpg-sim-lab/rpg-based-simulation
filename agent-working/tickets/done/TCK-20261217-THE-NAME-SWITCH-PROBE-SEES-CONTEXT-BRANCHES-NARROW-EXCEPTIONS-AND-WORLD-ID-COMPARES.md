---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES
phase: done
date: 2026-12-17
tags: [testing, architecture]
---

# TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES

## Title
The name-switch probe sees context branches, narrow exceptions and world-id compares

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
files 5; src 0; layers 1

## Request Summary
Design-review harness T0, first probes (lead-planner-u24 2026-12-17, inside owner #1093 7800994277). Three design principles from `docs/world_rules/design_principles.md` become mechanical checks by extending `tools/test_architecture/name_switch_scan.py`: P3 (factors, not branches), P4 (no narrow exceptions to a foundation rule) and P8 (never case-specific). Plan and sizing: `docs/plans/test_architecture/design_principle_probes.md`.

## Scope
New switch shapes in the same gating packages (`SCAN`), held by the same allowlist mechanism (a new row fails, a stale row fails):
1. `context` (P3): an `if`, `elif`, ternary, `while` test or `match` subject whose test reads a time-of-day, weather, season or terrain value directly: a bare name or attribute ending in `is_night`, `is_day`, `night`, `daytime`, `time_of_day`, `weather`, `season`, `biome` or `terrain` (alone, negated, or compared to a literal). The scan does not flag a value passed as a keyword argument (`perceives(..., night=night)`) or used as a multiplier.
2. `narrow_exception` (P4): a `BoolOp` `and` that holds a `context` read and a numeric threshold compare on another operand (`is_night and hunger >= 95`).
3. `world_id` (P8): a string literal equal to a world id (directory names under `data/worlds/`) or a scenario id (ids declared in `data/content/simulation_scenarios/*.yaml`), compared with `==`, `!=` or `in`, or used as a dict key in a gating package. Ids are read from the scan root, as `load_names` does.
4. Baseline: rows found at the PR's base sha go into the allowlist with a reason and ticket, as in #1156. A row whose shape is a physical limit (route cost on terrain, sight at night through a per-kind trait) gets a `reason` saying so; rpg-planner confirms those reasons before merge (rows are src decision code).
5. Module docstring: add the new shapes and their recorded limits. The limits are: only the same-expression shape for P4; names spelt another way are not seen; values copied across functions are not followed.

## Out of Scope
P7 numeric literals (separate ticket). P1 action-path probe: waits for the cognition milestone, because the brain rework reshapes those call paths (lead ruling 2026-12-17). Retiring any found row: that is rpg-planner's work.

## Acceptance Criteria
- AC1: unit cases for each new shape: one found case and one not-found case (keyword argument, multiplier, a non-world string).
- AC2: `world_id` reads ids from the scan root (temporary-tree unit case).
- AC3: `tests/architecture/test_no_name_switches_in_decision_paths.py` passes on the branch with the new baseline rows. The PR body lists the new row count per shape.
- AC4: every new allowlist row has a `reason` and a `ticket`. Physical-limit rows are confirmed by rpg-planner (comment id in the PR).
- AC5: mypy and the code-health gate are clean on the changed tools files.

## Related Tickets
TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES (#1156, the scan this extends); TCK-20261217-THE-NAME-SWITCH-PROBE-LABELS-ONLY-ENTITY-ROLE-SUBJECTS-AND-READS-IDS-FROM-ITS-SCAN-ROOT (held nits on the same file, may ride along); TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST (P7, second).

## Related Docs
docs/world_rules/design_principles.md (P3, P4, P8); docs/plans/test_architecture/design_principle_probes.md.

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/name_switch_scan.py; tests/architecture/name_switch_allowlist.yaml; tests/architecture/test_no_name_switches_in_decision_paths.py; tests/tools/ (scan unit tests).

## Assumptions / Open Questions
- Sizing on main 619c57d48: a regex over `if` tests found 36 in 21 files, most of which are keyword arguments or physical limits. The estimate is 5-10 real `context` rows. A naive world-id match on data file stems gave generic names (`resources`, `buildings`), so ids come only from `data/worlds/` and the scenario files.
- Testing: the scan is parse-only and needs no host slot. Any pytest run follows the host-slot rule (rpg-planner GO).
- After DESIGN-FIT work and outside M1's critical path (owner 7800994277).

## Durable state, lifecycle and clocks
None (test tooling; no sim state).

## Problem
Context branches (P3), narrow exceptions (P4) and world-specific logic (P8) are only caught by a reviewer reading the diff: `tools/test_architecture/name_switch_scan.py:65` gates names only.

## Approach
Add three shapes to the existing AST scan and allowlist instead of writing a new probe, so they reuse its package classification, rulings and stale-row checks.

## Revert Path
Revert the PR; the allowlist rows go with it.

## Implementation Notes
- Predicate spellings (`is_night(t)`, `getattr(x, "night")`, `ctx.get("night")`, also inside `bool()`) count as context reads: two real night branches are spelt that way.
- Any ordering compare counts as a threshold, because tuned thresholds are setting names.
- Row names carry the shape (`context:night`), so they never merge with a name row. Rows ruled fine cite this ticket, not the name-retirement ticket. Rows 5 (night) and 6 (weather) are debt and cite their retirement tickets `TCK-20261217-NIGHT-SEARCH-UTILITY-FACTOR-BECOMES-A-SHARED-DAY-NIGHT-SCORE-FACTOR` and `TCK-20261217-WEATHER-MULTIPLIERS-MOVE-TO-ONE-DATA-TABLE` (rpg-planner, PR #1160 comment 7801919018).
- rpg-planner ruled all 6 rows (AC4): PR #1160 comment 7801800580. Rows 5 (`scorers`) and 6 (`environment`) are baseline debt.
- AC2's test is `test_world_ids_are_read_from_the_scan_root`. Content ids of the name shapes are still read from the repository (the held nit ticket).

## Test Summary
At 075e32de7: tests/architecture 327 passed, mypy on the scanner clean, code-health OK. After that the allowlist reason and ticket text and the ticket assertion in the architecture test changed (its two real-tree checks pass called directly; CI runs the suite).

## Files Changed
`tools/test_architecture/name_switch_scan.py`, `tests/architecture/test_no_name_switches_in_decision_paths.py`, `tests/architecture/name_switch_allowlist.yaml`, `docs/plans/test_architecture/design_principle_probes.md`.

## Completion Summary
The scan now holds P3, P4 and P8 shapes. Baseline: `context` 6 rows (9 hits), `narrow_exception` 0, `world_id` 0.
