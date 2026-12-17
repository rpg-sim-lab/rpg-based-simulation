---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES
artifact_type: test_plan
phase: done
date: 2026-12-17
tags: [testing]
---

# test_plan for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES

All in `tests/architecture/test_no_name_switches_in_decision_paths.py`.

| AC | Test |
|----|------|
| AC1 | `test_every_name_switch_in_a_gating_package_is_an_allowlist_row_and_every_row_is_a_switch` with the new rows |
| AC2 | new cases in `test_each_switch_shape_is_found` and `test_data_by_id_and_other_kinds_are_not_found`; `test_a_string_id_compare_is_counted_once_and_not_as_an_int` |
| AC3 | the real-tree ratchet and the reason/ticket row test |
| AC4 | `test_the_scan_imports_nothing_from_src` (new; none existed) |
| AC5 | CI run of the branch; mypy on the scanner locally |
| loader | `test_the_id_sets_come_from_the_content_files`, `test_a_missing_or_empty_content_file_raises` |

## Proof Plan

- Level: unit (static scan on snippets and on the real tree).
- Proof kind: positive and negative cases per shape, plus the real-tree ratchet.
- Oracle source: the ticket's AC1 miss list and lane B's inventory rows (`6a8df6a39`).
- Expected effect: 8 newly found switches, all allowlisted; no other row changes.
- Selected commands: the Tests workflow on the PR (`tests/architecture`, `tests/tools`); `mypy tools/test_architecture/name_switch_scan.py` locally.
