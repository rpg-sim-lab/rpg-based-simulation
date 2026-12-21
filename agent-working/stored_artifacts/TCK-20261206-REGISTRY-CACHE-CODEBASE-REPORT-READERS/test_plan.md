---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS
artifact_type: test_plan
tags: [delivery, process-improvement]
---

# Test plan: codebase report readers and hybrid default index

Written at plan stage; nothing run. Tests run on CI through the draft PR; a local run needs rpg-planner's host slot first.

## New tests
- tests/codebase/test_code_health_impact.py
  - R1 `load_registry_entries()` default goes through `registry_cache.registry_entries` (monkeypatched to a sentinel list; the repo's committed file is not read).
  - R2 an injected path is read as before; a missing injected path returns `[]`.
  - R3 `build_impact_report` with `registry_cache.registry_entries` raising `RegistryUnavailable("boom")`: report `registry_unavailable == "boom"`, `required_tests` has naming-convention tests only, formatted text contains `unavailable: boom` and not the plain "(none found via registry" line.
  - R4 with an injected `registry_entries=[]` the field is `None` and the text has no registry line (available output unchanged).
- tests/codebase/test_pr_impact_report.py
  - P1 default load does not pass `docs/REGISTRY.yaml` (monkeypatch the loader, assert called with no path).
  - P3 loader raising `RegistryUnavailable`: every item's report carries the reason, the markdown has `registry:** unavailable: <reason>` per item and `required_tests_registry_hit_count:** unavailable`; no item looks like an empty-but-valid section.
  - P4 failure isolation test still green (one failing path does not hide the registry line).
- tests/tools/test_registry_cache.py: t12 and f2 (hybrid default index) restored from cec7cf7d9.

## Mutants (run once, by hand, outcome recorded in the ticket)
M-A default load swallows `RegistryUnavailable` and returns `[]`: R3 and P3 red. M-B `load_registry_entries` ignores an injected path: R2 red. M-C pr_impact_report still passes `docs/REGISTRY.yaml`: P1 red. M8 key the hybrid lru cache by path only: t12 red. M-D drop the `registry_unavailable` keyword pass-through to chi: P3 red.

## Scope of runs (AC6, from `git grep -l <module> -- tests` at 7d3521e06)
- codebase: tests/codebase/test_code_health_impact.py, test_pr_impact_report.py, test_domain_root_layout.py, test_codebase_health_baseline.py (names the registry file).
- hybrid_retrieval: tests/tools/test_hybrid_retrieval.py, test_registry_cache.py, test_context_packet_assembler.py, test_retrieval_events.py, test_retrieval_cache.py, test_knowledge_search.py, test_generate_retro.py, test_session_route.py, the three `test_*_decision.py` pin tests.
- Plus mypy on the touched modules (fresh MYPY_CACHE_DIR, --explicit-package-bases) and ruff on changed lines. Re-run the grep at implement time; this list is the plan-stage one.
