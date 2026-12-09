---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE
artifact_type: investigation
tags: [testing, delivery]
---

# Investigation

- `tools/test_architecture/impact_report.py` (read whole): recommendation only, `MAX_TESTS_LISTED` 60, `_Index.tests_importing()` over `tests/**/test_*.py`; `_module_of` maps `src/` only. Its docstring forbids narrowing: to be amended.
- `core_rpg_report.DOMAIN_IMPORT_PREFIXES` / `_SUBSTRATE_IMPORT_PREFIXES` map modules to domains by import root. They name no test directories, so R2's "domain trees" has no existing definition.
- `ci_workflow_test_coverage.file_is_fully_slow_marked` is the AST not-slow predicate to reuse.
- Source regexes: `/mnt/data2/tmp-u24/delivery-routes/scripts/test_kinds_rx.py`, sha256 426169aa4277de1d (verified). The study applied them to every `tests/**/*.py`; the tool will apply them to `test_*.py` only.
- `test.yml` T steps carry CI-only reporting flags (`--summary-out "$GITHUB_STEP_SUMMARY" --annotate`); `health check --summary-for` takes a file of changed paths, not a list.
- `validate_frontmatter.py` and `ticket_field_values.py` take one path each.
- AC5's S2a set is taken to be `m1-known-places-carcass-usability` (c7d9b5c17), pending confirmation.
