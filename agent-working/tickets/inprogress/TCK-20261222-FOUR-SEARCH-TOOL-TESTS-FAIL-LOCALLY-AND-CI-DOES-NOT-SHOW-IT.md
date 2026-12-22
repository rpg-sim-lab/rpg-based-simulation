---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-FOUR-SEARCH-TOOL-TESTS-FAIL-LOCALLY-AND-CI-DOES-NOT-SHOW-IT
phase: open
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-FOUR-SEARCH-TOOL-TESTS-FAIL-LOCALLY-AND-CI-DOES-NOT-SHOW-IT

## Title
Four search-tool tests fail locally and CI does not show it

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 0

## Request Summary
Asked by lead-planner-u24 on 2026-12-22, after the known gaps in the #1229 reviews (1229#7951250117, 1229#7951650692). Filed by agent-working-planner-u24.

## Scope
1. `tests/tools/test_knowledge_search.py`, two slow tests that also fail on main at af7c1cf46: a live-index query takes about 6.9 s against a 2 s limit (cause not known), and a ticket query returns no ticket (likely outdated by the 12-18 search down-weight). Find the cause of the slow query before touching its limit.
2. `tests/tools/test_search_mcp.py`, two tests fail when they run in one process after `test_search_server.py`, because that file replaces `sys.modules["knowledge_search"]` when it is imported and `test_search_mcp.py` uses `setdefault`. Each file loads its own stub without leaving it in `sys.modules`.

## Out of Scope
Search ranking changes. The index refresh. Raising the 2 s limit without a measured cause (a limit change goes to the owner).

## Acceptance Criteria
1. The three search test files pass in one process, in both orders.
2. The slow query's cause is written down with a measurement on the refreshed index; the test passes, or the owner has decided on the limit.
3. The ticket query test matches the current ranking rule and still fails when tickets cannot be found at all.

## Related Tickets
TCK-20261220-WORKING-LOG-DERIVED (#1229), TCK-20261218-SEARCH-DOWNWEIGHT-WIDER-HISTORY-ON

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_knowledge_search.py, tests/tools/test_search_mcp.py, tests/tools/test_search_server.py, tools/knowledge_search.py

## Assumptions / Open Questions
Measured by the implementer of #1229, not re-run by the planner; confirm the four test names at the start. Names: `test_query_completes_within_2_seconds`, `test_existing_ticket_query_still_works` (knowledge_search, slow) and, run after `test_search_server.py` at efbd95ce0, `TestRunSearchFusionWiring::test_lexical_only_match_surfaced`, `TestSingleServerFallbacks::test_search_lexical_ranks_by_bm25_alone_without_the_model`. Measure after the shared index refresh, because the live index is from 12-14.

## Durable state, lifecycle and clocks
None.

## Problem
CI skips the two slow tests and did not report the other two, so four red tests have no visible signal.

## Approach
Fix the stub leak first; then measure the query on the refreshed index.

## Revert Path
Revert the PR; tests only unless the slow query needs a tool fix.

## Implementation Notes
Measurement only, 2026-12-22, main 8858107a3 (main checkout), index refreshed by host job q272 (18953 chunks), `rpg_light.sh` (1G cap was enough), interpreter `.venv-knowledge`. No fix made yet.

| test | result | error | why CI does not show it |
|---|---|---|---|
| `TestQueryHappyPath::test_query_completes_within_2_seconds`, alone | fail | query took 6.33 s, limit 2 s | `slow`, so only slow-regression selects it; CI's `uv sync` does not install the `knowledge` extra, so it skips |
| `TestLiveQueryDocsMechanics::test_existing_ticket_query_still_works`, alone | fail | top 5 are all `docs/`, no ticket or investigation | same |
| `TestRunSearchFusionWiring::test_lexical_only_match_surfaced` | alone pass; after `test_search_server.py` fail | `'doc-rare' in []` | CI collects `test_search_mcp.py` before `test_search_server.py`; in that order 58 of 58 pass |
| `TestSingleServerFallbacks::test_search_lexical_ranks_by_bm25_alone_without_the_model` | alone pass; after `test_search_server.py` fail | `TypeError: expected string or bytes-like object, got 'MagicMock'` | same |

The last two fail the same way with the lean `.venv`; the first two skip there ("sentence-transformers / sqlite-vec not installed"). The CI skip is read from the workflow and that local run, not from a CI log. Not measured: where the 6.33 s is spent, and whether a ticket can be found at all under the current ranking.

## Test Summary

## Files Changed

## Completion Summary
