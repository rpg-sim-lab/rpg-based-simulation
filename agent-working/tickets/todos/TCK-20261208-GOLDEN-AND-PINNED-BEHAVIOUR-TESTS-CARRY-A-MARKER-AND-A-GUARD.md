---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-GOLDEN-AND-PINNED-BEHAVIOUR-TESTS-CARRY-A-MARKER-AND-A-GUARD
phase: open
date: 2026-12-08
tags: [testing]
---

# TCK-20261208-GOLDEN-AND-PINNED-BEHAVIOUR-TESTS-CARRY-A-MARKER-AND-A-GUARD

## Title
Golden and pinned behaviour tests carry a `pinned_behaviour` marker, and a guard keeps new ones marked

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Request Summary
The route scope's G set (TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE) finds golden and pinned tests by proxies: tests that read `tests/fixtures/**`, or whose names match golden, characteri, pinned, snapshot, fingerprint or hash. Those proxies give 42–112 files on 12-08 main.

The markers `e2e_golden` and `legacy_characterization` exist in `pyproject.toml`, but only 1 test file uses them. A durable set needs one marker and a guard. Follow-up adopted with the routes (#1045 7506452892, lead's track list).

## Scope
1. Register a `pinned_behaviour` marker in `pyproject.toml`: a test that compares engine or extractor output against a stored fixture or pinned value.
2. One tagging pass over the proxy set. Each file is read, and the marker is added only where the test really pins behaviour. The list of files tagged and files rejected goes in Implementation Notes.
3. A guard in `tests/architecture/`: any test file that reads `tests/fixtures/**` (by AST string constants or the FIXTURE_DIR pattern) carries `pinned_behaviour`, or appears in a small allowlist with a reason per entry.
4. The selector's G set switches to the marker, with the proxy kept as a fallback and reported.

## Out of Scope
- Changing any golden value or fixture. A re-pin is an owner ask.
- Slow tests' markers.

## Acceptance Criteria
- [ ] AC1: the marker is registered, and the tagging list (tagged and rejected, with reasons) is recorded here.
- [ ] AC2: the guard is red on a fixture test that reads `tests/fixtures/` without the marker, green with it (tested).
- [ ] AC3: no test changes behaviour. The diff is markers only, plus the guard and the selector switch.
- [ ] AC4: `tests/architecture` and the touched test files pass at `-n 1` in a host gap, under the route scope.

## Related Tickets
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE

## Related Docs
- `docs/testing/test_taxonomy.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `pyproject.toml` (markers)
- `tests/architecture/`
- `tests/fixtures/**`
- `tools/test_architecture/impact_report.py`

## Assumptions / Open Questions
- Starts after the selector ticket lands.

## Durable state, lifecycle and clocks
None.

## Problem
The golden set is found by name and text proxies, which drift as tests are added.

## Approach
One marker, one tagging pass, one guard.

## Revert Path
Revert the markers, the guard and the selector switch. The proxy stays.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
