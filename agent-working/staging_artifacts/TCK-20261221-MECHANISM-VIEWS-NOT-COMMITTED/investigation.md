---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-MECHANISM-VIEWS-NOT-COMMITTED
artifact_type: investigation
tags: [process-improvement]
---

# Investigation

## Readers of the 5 views (docs/brainstorm/mechanism_{verification_view,priority_view,registry_view,system_rollup_view}.md, mechanism_registry.html)
Code and CI:
- Makefile targets mechanism-verification-view, -priority-view, -registry-view, -system-rollup-view, mechanism-registry-html (write) and mechanism-registry-html-check (--check).
- .github/workflows/test.yml:722 `make mechanism-registry-html-check` (blocking, arch-docs job): compares the committed HTML. Stage B removes it or turns it into a generator-runs check.
- tools/test_architecture/route_scope.py:64 runs `generate_mechanism_priority_view.py --check` as a GENERATOR_CHECK: compares the committed priority view. Stage B.
- Each generator's own `--check` mode (STALE message) compares the committed file.
- generate_mechanism_registry_html.py links to the priority, verification and rollup views by relative path (and tests/unit/tools/test_mechanism_registry_html.py asserts those links). Stage B: those links become plain code names, or the make command.
- generate_mechanism_registry_view.py and generate_mechanism_priority_view.py name their sibling views in their own header text.
Tests that compare the committed copy: test_mechanism_registry_view.py (test_real_registry_view_is_up_to_date, make target), test_mechanism_system_rollup_view.py (equality, make target), test_mechanism_registry_html.py (equality, make target), test_mechanism_registry.py (verification view `--check` on the committed file; the make target already uses `make -n`), test_mechanism_priority_derivation.py (make target rewrote the tracked file: fixed in stage A).
Docs naming a view: docs/plans/mechanism_tier_model_initiative.md:66, docs/plans/simulation_semantic_control_plane/roadmap.md:208 (names the make command already), docs/plans/world_composition_precondition_gap_finding.md:82 (names the make command), docs/testing/core_rpg_test_baseline_2026-09-30.md:69 (history). registries/mechanisms.yaml:18 comment names all five. Stage B edits these lines only where a link target would disappear.
Search index: the views are docs under docs/ and are indexed by search_docs; untracking removes them from a fresh checkout's index (the generator can rebuild them).
Not a reader: src/, frontend, the doc registry (REGISTRY.yaml entries only cite the files as related code areas of old tickets).
Delivery-route replay fixture tests/tools/fixtures/delivery_route_replay.jsonl:295 records a past PR's file list; data only.

## Finding: only priority fails on a bad registry
The other four generators render a registry with a dangling depends_on without error; `make mechanism-registry-validate` (blocking in CI) is the check. The stage A control therefore asserts validate() fails on a broken registry.

Written at close of stage A (2026-12-21), after the build.
