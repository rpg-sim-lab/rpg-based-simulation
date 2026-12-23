---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-THREE-CORPUS-GUARDS-MOVED-BY-R3B-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-THREE-CORPUS-GUARDS-MOVED-BY-R3B-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES

## Title
Three corpus guards moved by R3b get owner-approved known-red entries until 2027-01-31

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Source: owner decision #1093 7984251615 (2026-12-23); status: dispatched to testing-implementer by testing-planner. It is an exception to the "no todo pickups until M1 closes" rule (#1093 7609112756), because the owner asked for it. R3b (PR #1249) turns three slow guards red, and rpg-planner ruled the moves accepted. Without entries, main's slow run reports them as unowned.

## Scope
1. Three exact-id entries in `tools/test_architecture/slow_known_reds.yaml`, prefix `tests.unit.worldassembly.test_corpus_diversity::`:
   - `test_urban_political_seed123_500t_cognition_grade_stability`
   - `test_urban_political_seed42_1000t_social_grade_stability`
   - `test_frontier_living_world_seed123_200t_combat_narrative_grade_stability`
   Each: ticket TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN, owner rpg-planner-ubuntu, added_on 2026-12-23, expires_on 2027-01-31, kind broken. The note gives the cause (R3b, #1249), base and head values with runs 51262664974 and 51262671299, the owner comment 7984251615, and "removed when the re-pin lands".
2. `tests/unit/tools/test_slow_regression_report.py`: take `urban_political_seed123_500t_cognition` out of RETIRED_AT_THE_COMBINED_REANCHOR and `urban_political_seed42_1000t_social` out of the "no owner after the baseline v1 re-anchor" list, with a comment naming the owner decision. Add a test that pins each of the three as owned only by its exact broken entry citing 7984251615, and that neighbouring guards (for example urban_political_seed123_1000t and frontier_living_world_seed42_200t) stay unowned.
3. `tests/unit/tools/test_kit_preflight.py::test_gate_v4_counts_only_python_processes_with_kit_words` fails when another seat runs python on the host (red once in q325). Make it count only processes the test started; the busy gate itself does not change.

## Out of Scope
Any SimQ pin, scorer or guard change. The perf and arena entries that expire 2026-12-31. The gate script.

## Acceptance Criteria
- AC1: each of the three guards matches its own entry; every other test in test_corpus_diversity.py keeps the owner it had; the lint is clean.
- AC2: the two existing "stays unowned" lists still hold for all other guards.
- AC3: the kit_preflight test passes while an unrelated python process with kit words runs, and still fails if the gate stops counting a python process of the test's own.
- AC4: tests/unit/tools/test_slow_regression_report.py and test_kit_preflight.py pass in CI.

## Related Tickets
TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN (owner of the reds; filed by PR #1249); TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED; TCK-20261221-THE-SIMQ-ROUTING-COGNITION-GUARDS-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES-AND-THE-5K-ENTRY-IS-REDATED (precedent).

## Related Docs
docs/testing/regression_policy.md (13.6).

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/slow_known_reds.yaml; tests/unit/tools/test_slow_regression_report.py; tests/unit/tools/test_kit_preflight.py.

## Assumptions / Open Questions
The PR merges after #1249: the owning ticket is filed there, and before it the three guards are green. While an entry stands it hides any other failure of the same test (accepted in the owner decision).

## Durable state, lifecycle and clocks
The entries expire on 2027-01-31; after that each red counts as EXPIRED and the slow run is red again.

## Problem
R3b moves three slow grade guards out of their pins, and the pins are re-measured only once, after the landing chain. Until then main's slow run would report three unowned reds.

## Approach
Three exact-id broken entries under the re-pin ticket, plus a lint test that pins them to the owner decision.

## Revert Path
Revert the PR; the three guards become unowned reds again.

## Implementation Notes
Values in the entry notes are read from the two SimQ runs' `rows.json` (base d4b3f3b4c, head 3b57a3401). The re-pin ticket cited by the entries is
filed by #1249, so this merges after it.

## Test Summary
Host job q340 at a601437f1: `test_kit_preflight.py` and `test_slow_regression_report.py`, 113 passed, 0 skipped, so the gate test itself ran beside its foreign probe (it skips in CI, which has no host gate). PR CI runs the lint tests too.

## Files Changed
tools/test_architecture/slow_known_reds.yaml; tests/unit/tools/test_slow_regression_report.py; tests/unit/tools/test_kit_preflight.py. Carried from
testing-planner's parking branch: the closed SimQ drift-job ticket with two plan docs, and three held tickets.

## Completion Summary
Three exact-id broken entries until 2027-01-31; the two "stays unowned" lists updated and each entry pinned by a test; the gate test now sees only
the processes it started, with a foreign probe running beside it.
