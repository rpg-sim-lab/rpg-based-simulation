---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST
phase: open
date: 2026-12-17
tags: [testing, architecture]
---

# TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST

## Title
A tuning-literal probe holds new numbers in decision code to a ruled allowlist

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Design-review harness T0, P7 "tuning lives in data" (`docs/world_rules/design_principles.md`; basis owner #715 6997644382, #1093 7800994277; lead-planner-u24 rulings 2026-12-17). A new numeric constant (rate, radius, threshold, timer) in a gating decision package fails a test unless it has a ruled allowlist row. Plan and sizing: `docs/plans/test_architecture/design_principle_probes.md`.

## Scope
1. New parse-only AST scan `tools/test_architecture/tuning_literal_scan.py`, using the same gating package list as `name_switch_scan.SCAN` (import it; do not copy it). It finds:
   - module- and class-level UPPER_CASE names bound to an int or float literal;
   - int or float literals in a comparison, except 0, ±1, 2, 0.5, 1.0 and 100. The exempt set is data in the module and is named in the docstring.
   An int member of an `Enum`, `IntEnum`, `Flag`, `IntFlag` or `StrEnum` subclass is an identifier and is not scanned; a float member is (testing-planner, plan approval 2026-12-22).
   Lower-case dataclass field defaults are not scanned (recorded limit: 453 on c0d9f5d3f).
   Float literals in arithmetic are not scanned (recorded limit: they give the most false positives).
2. Allowlist `tests/architecture/tuning_literal_allowlist.yaml`. A row is (file, symbol, value) with a count. Each row has a `class`:
   - `unruled`: allowed only for rows present at the baseline sha recorded in the file header. A new unruled row fails.
   - `law`: has `ledger_id` (a `docs/parity_ledger/*.yaml` entry id, which the test checks exists) or, when no entry exists, `bible` (chapter and section). A `bible`-only row is reported as a gap and does not fail.
   - `move`: has `ticket` (a move-to-data ticket, one per package; the ticket lists its rows or names the allowlist filter that selects them).
   - `not_tuning`: has `reason` (an index, epsilon or unit conversion).
   The baseline rows are frozen in `tests/architecture/tuning_literal_baseline.yaml`, whose sha256 the test pins; a moved `unruled` row names its baseline key in `renamed_from`.
   A ruling is never written for rpg-planner: every baseline row is `unruled`.
3. Test `tests/architecture/test_no_new_tuning_literals_in_decision_paths.py`. It fails on: a new row; a stale or over-counted row; a non-baseline `unruled` row; a `law` row whose ledger id is missing; a `move` row without a ticket. It prints the count per class and the gap count.
4. CLI: `python -m tools.test_architecture.tuning_literal_scan [--json]`.

## Out of Scope
Ruling the rows (rpg-planner, after M1). Moving any value to data (the per-package move tickets). Arithmetic literals. P1, P3, P4, P8 (other tickets).

## Acceptance Criteria
- AC1: unit cases: a found and a not-found case per shape; an exempt literal; a class-level constant.
- AC2: every test failure mode in Scope 3 has a unit case on a temporary allowlist.
- AC3: the baseline has only `unruled` rows, and the header records the baseline sha. The PR body gives the row count (estimate on main 619c57d48: about 170 named constants in 72 files and 224 compare literals).
- AC4: mypy and the code-health gate are clean; tests/architecture passes.
- AC5: rpg-planner sets the ruling deadline at the M1-close triage (owner #1093 7799439206), and it is recorded here then. Until then the probe only stops growth.

## Related Tickets
TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES (first; P3+P4, P8); TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES (#1156, allowlist pattern).

## Related Docs
docs/world_rules/design_principles.md (P7); docs/plans/test_architecture/design_principle_probes.md; docs/parity_ledger/.

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/tuning_literal_scan.py (new); tests/architecture/tuning_literal_allowlist.yaml (new); tests/architecture/test_no_new_tuning_literals_in_decision_paths.py (new); tests/tools/ (scan unit tests).

## Assumptions / Open Questions
- Ruling deadline: set by rpg-planner at the M1-close triage (owner #1093 7799439206; lead 2026-12-17), recorded in AC5.
- Parse-only, so no host slot is needed to scan. Any pytest run follows the host-slot rule.
- Starts after the context/world-id ticket (lead order).

## Durable state, lifecycle and clocks
None (test tooling; no sim state).

## Problem
Tuning numbers keep landing in src decision code, against owner #715 6997644382. Only a reviewer reading the diff catches them.

## Approach
Use an allowlist-baselined AST probe that stops growth now. It holds rulings as explicit classes instead of guessing them, so rpg-planner rules the backlog later without the probe changing.

## Revert Path
Revert the PR.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
