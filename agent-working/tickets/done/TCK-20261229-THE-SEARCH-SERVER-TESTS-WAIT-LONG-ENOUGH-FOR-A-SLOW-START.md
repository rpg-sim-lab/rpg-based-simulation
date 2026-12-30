---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-SEARCH-SERVER-TESTS-WAIT-LONG-ENOUGH-FOR-A-SLOW-START
phase: done
date: 2026-12-29
tags: [ai]
---

# TCK-20261229-THE-SEARCH-SERVER-TESTS-WAIT-LONG-ENOUGH-FOR-A-SLOW-START

## Title
The tests of the shared search server no longer fail when the test server starts slowly

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
rpg-planner, 2026-12-29: a test of the search server failed on PR #1493, which does not touch it (CI run 52494477092, "Tools · f–z").

## Scope
The start limit in the shared test setup of tests/tools/test_search_shared.py.

## Out of Scope
The client's own limit of 12 seconds, which users feel.

## Acceptance Criteria
1. A test server that needs 13 seconds to start no longer fails the test that failed.
2. The same slow start with the old limit gives the CI error.
3. All tests of the file pass.

## Related Tickets
TCK-20261018-SEARCH-SHARED-SINGLE-SERVER-FROM-MAIN-CHECKOUT

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_search_shared.py, tools/search_shared.py

## Assumptions / Open Questions
The CI log does not say how long the start took. A start of over 12 seconds gives the same error; if a test fails at 60 seconds, the cause is another one.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The client waits 12 seconds for a new server. On a busy CI machine the small test server took longer, so the test got "server starting" instead of an answer.

## Approach
The test setup waits up to 60 seconds. The tests check who answers and which server stays, not how fast a process starts. Tests that need a short limit still set their own.

## Revert Path
Revert the commit.

## Implementation Notes
One constant for the start limit and for the wait at the end of a test.

## Test Summary
Light run of the file: 46 passed in 48 seconds. Control with a start of 13 seconds: passes with the new limit, fails with the old one with the same error as in CI.

## Files Changed
tests/tools/test_search_shared.py

## Completion Summary
A slow start no longer fails these tests. The server and its client are unchanged.
