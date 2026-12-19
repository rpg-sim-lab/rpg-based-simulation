---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES
artifact_type: test_plan
phase: done
date: 2026-12-17
tags: [testing]
---

# test_plan for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES

All in `tests/architecture/test_no_name_switches_in_decision_paths.py`.

| AC | Test |
|----|------|
| AC1 | `test_each_principle_shape_is_found`, `test_factors_arguments_and_other_strings_are_not_found`, `test_a_context_compare_is_one_read_and_not_a_narrow_exception` |
| AC2 | `test_world_ids_are_read_from_the_scan_root`, `test_a_scan_root_with_no_scenario_ids_raises` |
| AC3 | the real-tree ratchet with the new rows |
| AC4 | `test_every_allowlist_row_has_a_reason_and_cites_its_ticket` |
| AC5 | mypy on the scanner; the code-health gate |

## Proof Plan

- Level: unit (static scan on snippets and on the real tree).
- Proof kind: positive and negative cases per shape, plus the real-tree ratchet.
- Oracle source: P3, P4 and P8 in `docs/world_rules/design_principles.md`; the ticket's Scope list.
- Expected effect: a new context branch, narrow exception or world-id compare in a gating package fails the architecture test.
- Selected commands: `pytest tests/architecture -n 1`; `mypy tools/test_architecture/name_switch_scan.py`; `make code-health`.
