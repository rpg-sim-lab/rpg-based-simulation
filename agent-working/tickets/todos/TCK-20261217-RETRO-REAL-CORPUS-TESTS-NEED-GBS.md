---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261217-RETRO-REAL-CORPUS-TESTS-NEED-GBS
phase: open
date: 2026-12-17
tags: [agent-monitoring, retro]
---

# TCK-20261217-RETRO-REAL-CORPUS-TESTS-NEED-GBS

## Title
Six test_generate_retro tests still load the whole real tools corpus, so a local run of the file needs GBs

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 1-2; src 0; layers 0

## Request Summary
Follow-up of TCK-20261217-RETRO-MAIN-TEST-LOADS-REAL-TOOLS-CORPUS (PR #1149), found by agent-working-implementer-u24. Filed by agent-working-planner-u24.

These tests in `tests/tools/test_generate_retro.py` read the real `agent-working/agent-monitoring/data` tools corpus on purpose: 294 shards, 134 MB of JSONL on the u24 checkout, several GB as Python dicts.
- test_correlation_real_corpus_produces_a_real_number
- test_parity_index_readpath_call_count_matches_real_corpus_state
- test_skill_usage_section_matches_real_corpus_counts
- test_backend_testing_post_fix_state_not_currently_flagged
- test_zero_invocation_flag_current_domain_skills_all_excluded_on_real_corpus
- test_real_corpus_api_design_and_performance_covered_not_flagged

RPG kits under a 6 GB MemoryMax cannot run the file whole. Their cost also grows every week.

## Scope
1. Per test, decide what it really checks:
   - If it checks a code path, replace the real corpus with a small fixture (synthetic rows, or a few real rows copied into the test).
   - If it checks a fact about the real data, load only the files it needs (one week, or the shards that matter) and stream them, never the whole corpus. Otherwise mark it `slow` with a one-line reason.
2. Load the real corpus at most once per session if more than one test still needs it (a module-scoped fixture).
3. Record each test's decision and its CI junit time, before and after, in the Completion Summary.

## Out of Scope
- generate_retro.py behaviour.
- Closing old weeks (`make agent-monitoring-close-week`).

## Acceptance Criteria
1. No test in the file loads the whole real tools corpus in the default (`not slow`) selection.
2. Any test marked `slow` carries its reason. A test that changes from checking real data to checking a fixture says what real-data check it gave up, and the planner rules on it (a test-expectation change).
3. CI green, tools a–e and f–z. Locally, only test_generate_retro.py, and only with rpg-planner's host slot.
4. rpg-planner is told when it lands.

## Related Tickets
TCK-20261217-RETRO-MAIN-TEST-LOADS-REAL-TOOLS-CORPUS. overlap scan: none duplicate.

## Related Docs
docs/guides/agent_monitoring.md.

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_generate_retro.py.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Six retro tests load the whole real tools corpus, so the test file cannot run under a 6 GB memory cap.

## Approach
Use fixtures or bounded reads instead, or mark the test `slow` with a reason.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
