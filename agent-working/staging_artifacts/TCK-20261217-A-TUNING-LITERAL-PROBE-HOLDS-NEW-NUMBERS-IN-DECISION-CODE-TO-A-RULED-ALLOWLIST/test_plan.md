---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST
artifact_type: test_plan
phase: open
date: 2026-12-22
tags: [testing]
---

# test_plan for TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST

## `tests/tools/test_tuning_literal_scan.py` (synthetic sources and trees)
- Constants: module, class, annotated, negative, leading underscore found; lower-case name, function-local, bool, string, call result, Enum member not found.
- Compares: int and float literal, both sides, chained compare, tuple member found; each exempt value and arithmetic literal not found; exempt-valued constant is still found.
- Symbols: nested class and function qualified names, `<module>`; same value twice counts 2; only SCAN packages are read; `SCAN` is the imported object.
- Checks on a temporary allowlist and baseline: new literal; stale row; over-counted row; under-counted row; non-baseline `unruled` row; `unruled` count above the baseline; `law` with a missing ledger id; `law` with a real id; `bible`-only row passes and counts as a gap; `law` with neither; `move` without ticket; `not_tuning` without reason; unknown class; duplicate key; valid `renamed_from`; `renamed_from` while the old key is still found, with a wrong value, or claimed twice.
- CLI: text and `--json`.

## `tests/architecture/test_no_new_tuning_literals_in_decision_paths.py`
- The real tree matches the allowlist; the baseline digest matches the pin; the allowlist header sha equals the baseline sha.

## Running
CI on a draft PR (`tests/architecture` and both `tests/tools` jobs). The scan itself is parse-only and needs no host slot. Local pytest, mypy and the code-health gate only with a slot from rpg-planner.

## Negative control
Add one literal to a temporary copy of a gating file in a synthetic tree and confirm the check fails.
