---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS
phase: done
date: 2026-12-06
tags: [delivery, process-improvement]
---

# TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS

## Title
The two codebase impact reports read the registry through the shared loader (Phase 1b)

## Status
DONE

## Tier
standard

## Route
R1

## Type
refactor

## Priority
P2

## Estimate
files 7; src 0; layers 1

## Request Summary
Phase 1b of TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (option B, owner #1045 7452132670). The lead split Phase 1 at #1045 7460363092 (D1): 1a (the loader `tools/registry_cache.py` and the three agent-working readers) shipped first; these two readers are codebase-owned; with no codebase seat live, the owner approved the change on #1093 7836579723 item 1 (2026-12-18). It is a speed-up (#1093 7836193209 item 3) and is exempt from the process-ticket freeze. Phase 2's owner ask waits for this ticket.

## Scope
- `codebase/reports/code_health_impact.py::load_registry_entries`: the default (no path) goes through `registry_cache.registry_entries()`; an injected path is read as today; a missing or ungeneratable registry no longer returns `[]`: the report marks its registry section `unavailable: <reason>`.
- `codebase/reports/pr_impact_report.py` (l.55 on 27ebb86b8): stop passing `repo_root / "docs" / "REGISTRY.yaml"`; pass nothing.
- ~~`tools/hybrid_retrieval.py::load_default_registry_index()`~~ DROPPED, R1 (planner review of plan ec2941ff9): it has no production caller on main and would shift hybrid_retrieval.py line cites again. Phase 2 does not need it. Original text follows: `tools/hybrid_retrieval.py::load_default_registry_index()` (moved here from Phase 1a after CI, lead's option A, #1045 7461446384): a default-path function beside `load_registry_index`, built from `registry_cache.ensure_registry()`; the path-taking function stays; a vanished file is retried once and then raises `RegistryUnavailable`, never `{}`; a damaged file raises `RegistryUnavailable`. It was written and tested in the 1a branch (35 tests, M8 mutant) and is recoverable from commit cec7cf7d9 on `agent-working-registry-cache-loader` (`git show cec7cf7d9:tools/hybrid_retrieval.py`).
- Tests for all three readers, including the unavailable case (never a populated-looking empty section); the two hybrid tests (`test_t12_hybrid_retrieval_default_index...`, `test_f2_hybrid_default_index...`) and mutant M8 come back with the hunk.

## Out of Scope
- `codebase_health_baseline.py` / `codebase_health_snapshot.py` (they measure the committed file; Phase 2 retires or recomputes that metric).
- Any change to the loader itself.

## Acceptance Criteria
1. codebase-planner OKs the two hunks before Implement (cited in the ticket).
2. Both reports load through the loader by default; an explicit path is unchanged.
3. A test per report: generator failure gives the `unavailable` marker, not an empty section.
4. The parent ticket's AC1 rows 2 (hybrid_retrieval) and 4-5 are met.
5. Owner OK on the 3 hash pins, `test_{exact_lookup_convention,context_kind_priority,stored_artifact_kind}_decision.py::test_no_code_changes_to_named_tools_modules` (rehash or retire), logged on #1045 before Implement. Each pins the sha256 of `tools/hybrid_retrieval.py` (706b9b4b on main) and of `tools/context_packet_assembler.py`; a pin change is an owner ask.
6. Before Implement, `git grep -l "<changed module>" -- tests` is run for every module the change touches, and every test file it lists is run (the 1a slip: three pin tests were missed).

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (parent, Phase 1a; plan §5 rows 4-5)
- TCK-20261206-DOCS-REGISTRY-UNTRACK-PHASE-2 (waits for this)
- TCK-20261206-SESSION-ROUTE-OWNS-REGISTRY-AND-SEARCH-TOOLS (route ownership of `tools/registry_cache.py`, `tools/registry_query.py` and `tools/hybrid_retrieval.py`; overlap scan, same files, not a duplicate)

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS/plan.md (once closed)

## Related Code Areas
- codebase/reports/code_health_impact.py
- codebase/reports/pr_impact_report.py
- tools/hybrid_retrieval.py
- tools/registry_cache.py

## Assumptions / Open Questions
- Needs a codebase seat (none running on 12-06): the owner approved the codebase-owned hunks on #1093 7836579723 item 1 (2026-12-18); that is the AC1 OK.
- AC5 (hash pins) is moot: #1163 removed the `tools/hybrid_retrieval.py` hash from all three pin tests (only `tools/context_packet_assembler.py` is still pinned and this ticket does not touch it). See investigation.md.

## Durable state, lifecycle and clocks
N/A: advisory report tooling, no src change.

## Problem
Both reports still open the committed `docs/REGISTRY.yaml`, and a missing file silently yields `[]`; Phase 2 cannot untrack the file while they do.

## Approach
Two small default-path hunks plus tests, as planned in the parent's plan §5.

## Revert Path
Revert the PR; the reports open the committed file again.

## Implementation Notes
Plan ec2941ff9 approved with notes (planner; to the lead). R1: hybrid hunk, its tests t12/f2 and mutant M8 are dropped; no wait on #1168. R2: codebase/reports import the loader as a package (`from tools.registry_cache import RegistryUnavailable, registry_entries`), no sys.path insert; checked read-only that the package import works and shares one `RegistryUnavailable` with the top-level name. R3: formatters print `registry: unavailable (<reason>)` on its own line and never a 0 count; one test per report parses the text and asserts it. No code until the lead's OK is relayed.

## Test Summary
Not run locally: rpg-planner said NOT NOW (q94 holds the host, about 2h); the tests run on CI through the draft PR. Static: ruff clean on both report modules, ast parse of all four files, mypy shows only errors already on main (code_health_impact l.140/157, codebase_health_baseline). New tests: 4 in test_code_health_impact.py (default goes through the loader, injected path unchanged, unavailable marks the report, available adds no line) and 2 in test_pr_impact_report.py (no path passed, unavailable per item with no hit-count line). KNOWN GAP: mutants M-A to M-D from test_plan.md were not run (no host slot); they stay listed for a host gap. Test scope by git grep -l: tests/codebase/{test_code_health_impact,test_pr_impact_report,test_domain_root_layout}.py, tests/tools/test_test_scope_coverage_static.py; test_codebase_health_baseline.py (names the registry file) is unaffected.

CI #1169 at ab6c1b576 failed 2 tests in test_pr_impact_report.py, both test-side (planner ruling): (1) the exact-field-set test now includes registry_unavailable (14th field, intended contract change) and is renamed ..._renders_all_real_fields_...; (2) the broad assert that no report line ends in `:** 0` is removed (it caught legitimate zeros such as churn_lines_changed); the required_tests_registry_hit_count assert stays.

## Files Changed
codebase/reports/code_health_impact.py, codebase/reports/pr_impact_report.py, tests/codebase/test_code_health_impact.py, tests/codebase/test_pr_impact_report.py, ticket and staging artifacts.

## Completion Summary
Both reports load the registry through tools/registry_cache by default (package import, no sys.path insert); an unavailable registry prints "registry: unavailable (<reason>)" and no 0 hit count. The hybrid_retrieval hunk was dropped (R1). AC5 moot (no pin names hybrid_retrieval). Revert: revert the PR.
