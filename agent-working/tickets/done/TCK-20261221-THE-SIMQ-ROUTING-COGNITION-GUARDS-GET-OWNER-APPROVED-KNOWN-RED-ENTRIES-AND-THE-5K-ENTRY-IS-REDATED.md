---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261221-THE-SIMQ-ROUTING-COGNITION-GUARDS-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES-AND-THE-5K-ENTRY-IS-REDATED
phase: done
date: 2026-12-21
tags: []
---

# TCK-20261221-THE-SIMQ-ROUTING-COGNITION-GUARDS-GET-OWNER-APPROVED-KNOWN-RED-ENTRIES-AND-THE-5K-ENTRY-IS-REDATED

## Title
The simq_routing_test seed42 COGNITION guards get owner-approved known-red entries and the behavioral_5k entry is re-dated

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
files 3; src 0; layers 1

## Request Summary
Source: rpg-planner's request of 2026-12-21, carrying owner decision #1093 7897963334 items 1-2; status: dispatched to testing-planner and done. testing-planner owns `tools/test_architecture/slow_known_reds.yaml`, so it makes both edits: a new known-red entry for the two simq_routing_test seed42 COGNITION corpus guards (500t and 1000t), and the behavioral_5k entry's expiry moved from 2026-12-31 to 2027-01-31.

## Scope
1. Two exact-id entries (no wildcard) for `tests.unit.worldassembly.test_corpus_diversity::test_simq_routing_test_seed42_{500t,1000t}_cognition_grade_stability`: ticket TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED, owner rpg-implementer-2, added_on 2026-12-21, expires_on 2027-01-15, kind broken, rpg-planner's note plus the owner exemption id.
2. `tests.regression.test_behavioral_5k*`: expires_on 2027-01-31, note gets "Re-dated 2026-12-21 (#1093 7897963334): rebaseline waits on systemic_foundation."
3. The lint test: the two guards leave RETIRED_AT_THE_COMBINED_REANCHOR (which pins them as unowned), and a new test pins that each is owned only by this exact broken-kind entry citing 7897963334, while the seed123 guards stay unowned.

## Out of Scope
Fixing the COGNITION scorer or the test (rpg's ticket). The perf/arena entries that also expire 2026-12-31.

## Acceptance Criteria
- AC1: each guard matches its own exact entry; no other corpus guard gains an owner; the lint finds no shadowed entry.
- AC2: the behavioral_5k entry expires 2027-01-31 and its note cites 7897963334.
- AC3: tests/unit/tools/test_slow_regression_report.py and test_known_reds.py pass in CI.

## Related Tickets
TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED (owner of the reds); TCK-20261007-BEHAVIORAL-5K-REBASELINE-AFTER-THE-STARVATION-CHAIN-LANDS; TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL (retired the guards); TCK-20261215-THREE-UNOWNED-RPG-SLOW-REDS-GET-KNOWN-RED-ENTRIES (precedent).

## Related Docs
docs/plans/test_architecture/reference/regression_policy.md (§13.6).

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/slow_known_reds.yaml; tools/test_architecture/known_reds.py; tests/unit/tools/test_slow_regression_report.py.

## Assumptions / Open Questions
Both edits loosen a gate, so they need the owner; the owner approved them on #1093 7897963334. That decision is the "own owner exemption" that ruling #715 7090968271 (a corpus guard red again stays UNOWNED unless flaky) asks for. The two guards are separate test functions, not param ids, so the existing fnmatch matcher takes them exactly and nothing was widened.

## Durable state, lifecycle and clocks
The new entries expire on 2027-01-15 and the 5k entry on 2027-01-31; after that each red counts as EXPIRED and the run is red again.

## Problem
Main's Slow regression reports the two routing COGNITION guards as UNOWNED (run 50603342732), and the 5k entry expires on 2026-12-31 while its rebaseline still waits on systemic_foundation.

## Approach
Append two exact-id entries, change one expiry date and note, and move the two guards from the "must stay unowned" pin list into a pin that requires this owner exemption.

## Revert Path
Revert the commit: the two guards go back to UNOWNED, and the 5k entry expires on 2026-12-31.

## Implementation Notes
Local checks import only tools/test_architecture/known_reds.py (stdlib + yaml); pytest was not run locally because tests/conftest.py imports src, which needs a host slot. CI runs the lint.

## Test Summary
Local: load + lint_known_reds gave 8 entries and no problems; owner_of gave broken / 2027-01-15 / note cites 7897963334 for both guards, None for both seed123 guards and the three other retired guards, and 2027-01-31 for behavioral_5k. ast.parse of the edited test file passed. CI: on the PR head.

## Files Changed
tools/test_architecture/slow_known_reds.yaml; tests/unit/tools/test_slow_regression_report.py; this ticket.

## Completion Summary
Two owner-approved known-red entries were added (expiring 2027-01-15), the behavioral_5k entry was re-dated to 2027-01-31, and the lint pins follow the owner exemption.
