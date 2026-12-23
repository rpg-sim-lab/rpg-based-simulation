---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-FOUR-SEARCH-TOOL-TESTS-FAIL-LOCALLY-AND-CI-DOES-NOT-SHOW-IT
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-FOUR-SEARCH-TOOL-TESTS-FAIL-LOCALLY-AND-CI-DOES-NOT-SHOW-IT

## Title
Four search-tool tests fail locally and CI does not show it

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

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
CI skips the two slow tests and did not report the other two, so four red tests have no visible signal. The stub leak was the module-level write at `tests/tools/test_search_server.py:26` on main d4b3f3b4c.

## Approach
Fix the stub leak, measure the query, and move the time limits to where the owner put them (#1093 comment 7959245505): 2 s for the loaded search, 15 s for a fresh command.

## Revert Path
Revert the PR; test files only.

## Implementation Notes
Measurement only, 2026-12-22, main 8858107a3 (main checkout), index refreshed by host job q272 (18953 chunks), `rpg_light.sh` (1G cap was enough), interpreter `.venv-knowledge`. No fix had been made at that point.

| test | result | error | why CI does not show it |
|---|---|---|---|
| `TestQueryHappyPath::test_query_completes_within_2_seconds`, alone | fail | query took 6.33 s, limit 2 s | `slow`, so only slow-regression selects it; CI's `uv sync` does not install the `knowledge` extra, so it skips |
| `TestLiveQueryDocsMechanics::test_existing_ticket_query_still_works`, alone | fail | top 5 are all `docs/`, no ticket or investigation | same |
| `TestRunSearchFusionWiring::test_lexical_only_match_surfaced` | alone pass; after `test_search_server.py` fail | `'doc-rare' in []` | CI collects `test_search_mcp.py` before `test_search_server.py`; in that order 58 of 58 pass |
| `TestSingleServerFallbacks::test_search_lexical_ranks_by_bm25_alone_without_the_model` | alone pass; after `test_search_server.py` fail | `TypeError: expected string or bytes-like object, got 'MagicMock'` | same |

The last two fail the same way with the lean `.venv`; the first two skip there ("sentence-transformers / sqlite-vec not installed"). The CI skip is read from the workflow and that local run, not from a CI log. Not measured: where the 6.33 s is spent, and whether a ticket can be found at all under the current ranking.

Stub leak fixed in f7926b158 (test files only). The three search test files in one process, `-m "not slow and not extra_slow"`: base fails 2 in the order server, mcp, knowledge and passes in the reverse; fixed passes 146 in both orders (lean `.venv`: 139 passed, 7 skipped). All 20 test files naming these modules: 578 passed. Eight tests in `test_search_server.py` imported `tools.search_server` at run time, which would now load the real `knowledge_search`; they use the stubbed module instead.

Slow query split, 2026-12-22, `.venv-knowledge`, `rpg_light.sh` 1G, 6 cores, queue job q273 running beside it (load 4 to 10, so the walls are higher than the 6.33 s above). Seconds, runs 1 / 2 / 3 (run 1 is the first, not a cold cache):

| stage | 1 | 2 | 3 |
|---|---|---|---|
| import sentence_transformers | 8.14 | 6.19 | 6.68 |
| interpreter start and exit | 1.19 | 1.15 | 1.33 |
| BM25 load | 0.53 | 0.39 | 0.47 |
| staleness check | 0.44 | 0.23 | 0.29 |
| query encode | 0.43 | 0.29 | 0.33 |
| model load | 0.37 | 0.32 | 0.32 |
| vector query, BM25 ranking, fusion | 0.26 | 0.27 | 0.27 |
| import knowledge_search, rest | 0.12 | 0.11 | 0.13 |
| wall | 11.48 | 8.95 | 9.82 |

No network call (socket spy empty; `knowledge_search` sets `HF_HUB_OFFLINE=1` itself). Plain CLI, three more runs: wall 12.68 / 10.51 / 10.28 s, CPU 9.12 / 8.70 / 8.84 s. `-X importtime`, self time: torch 2.17, transformers 1.77, scipy 1.10, sum of all 6.53 s. 2 s limit not touched.

Ticket ranking (middle done ticket by name of 07, 09, 12; top 20; any row of the ticket):

| ticket | by title | by id |
|---|---|---|
| TCK-20260711-SIMQ-TRACEABILITY-PATH-INTEGRATION-TEST | 2 | 1 |
| TCK-20260914-COGNITION-BUNDLE-SET-WHOLE-OBJECT-REPLACE-HAZARD | 7 | 1 |
| TCK-20261214-SIMQ-ANCHORS-... | 3 | 1 |

An id query is exempt from the history down-weight (`named_by_query`). Test 2 not rewritten: one title query is outside the top 5; waiting for the planner.

Test 2 rewritten as the planner decided (476426b18): the 0711 ticket, by id in the top 5 and by title in the top 10. Green on the live index; on a copy with its 3 rows removed (keyword file rebuilt to match) it fails with "is not in the top 5". The id check fails first, so the title check was not seen red on its own. A copy trimmed in the database only, not in `bm25.pkl`, made the query crash with a `KeyError` instead.

Warm against cold, 2026-12-22 16:27Z, after q273 ended; no other agent-working job, but rpg job q274 was running (load 2.7 to 3.2 on 6 cores). Warm: one process, `search_mcp._run_search(..., with_staleness=True)` in-process (`RPG_SEARCH_SHARED=0`; seats normally reach a shared server). First call with imports already done 5.46 s; five different queries 0.42, 0.41, 0.34, 0.39, 0.32 s, of which the staleness check is 0.13 to 0.16 s. Cold CLI command: 7.25, 7.08, 6.83 s.

**Dropped limit, pending the owner (2026-12-22).** Both slow tests carried the 2 s check. 476426b18 removes it from `test_existing_ticket_query_still_works` (`assert elapsed < 2.0`) on a mistaken instruction: the planner had read a cut-off listing and took it that the test never checked time, and the implementer had the line in view and did not say so. The removal needs the owner's yes, asked together with the limit for the other test. If the answer is no, the time check goes back into both. No code change until then.

Title check seen red by itself (scratch copy): the ticket's 3 rows rewritten to hold only its id (text, vector and keyword file). The id check passes, then the test fails with "is not in the top 10" for the title query.

**Owner decision, #1093 comment 7959245505:** 2 s applies to the loaded search, 15 s to a fresh command. This settles the pending item above: the time check is back in `test_existing_ticket_query_still_works` at 15 s for each of its two commands, `test_query_completes_within_2_seconds` is renamed `test_fresh_query_command_answers_within_15_seconds`, and `test_loaded_search_answers_within_2_seconds` is new. CI does not appear to run these tests, so they guard local runs only; the 15 s limit may fail now and then on a very busy machine. No retries.

## Test Summary
On the merged tree (70a4f9e7f, main d4b3f3b4c):
- Three search test files in one process, `-m "not slow and not extra_slow"`, both orders: 146 passed, 29 deselected (`.venv-knowledge`); 139 passed, 7 skipped (lean `.venv`).
- The three limit tests against the main index, through a scratch runner that points them at it: 3 passed; with a delay patched in, 4 of 4 red with the limit message (fresh command, ticket id command, ticket title command, loaded search). Load was high (up to about 12).
- In a worktree without its own index the three skip, as the other live-index tests do.

## Files Changed
- `tests/tools/test_knowledge_search.py`
- `tests/tools/test_search_mcp.py`
- `tests/tools/test_search_server.py`

## Completion Summary
The two search test files no longer leave their stub in `sys.modules`; the ticket query test asks for one done ticket by id and by title; the time limits follow the owner's decision.
