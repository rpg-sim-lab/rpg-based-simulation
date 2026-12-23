---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT
artifact_type: plan
tags: [process-improvement]
---

# Plan

Written at close.

1. `tests/conftest.py`: `_take_src_snapshot()` (the old module-level steps 1-4 and the registry captures, in order, in a NamedTuple `_SNAPSHOT`), a MetaPathFinder that runs it at the first `src` import, the five fixtures restore only when `_SNAPSHOT` exists, the mocked-rng fixture returns early without src.
2. Tests: `tests/tools/test_root_conftest_lazy_src.py` (no src in a src-free run; snapshot digest equals the old computation) and `tests/unit/core/test_root_conftest_registry_isolation.py` (a dirty/restored pair per fixture).
3. Evidence: one host kit, base vs head, unit + integration + architecture; failing test ids compared.
