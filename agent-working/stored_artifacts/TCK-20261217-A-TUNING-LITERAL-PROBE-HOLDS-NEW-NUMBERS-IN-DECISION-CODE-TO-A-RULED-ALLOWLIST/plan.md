---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST
artifact_type: plan
phase: done
date: 2026-12-22
tags: [testing]
---

# plan for TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST

No code before testing-planner approves this plan.

## Files
1. `tools/test_architecture/tuning_literal_scan.py`: scan, checks, CLI.
2. `tests/architecture/tuning_literal_allowlist.yaml`: rows with class.
3. `tests/architecture/tuning_literal_baseline.yaml`: the frozen baseline (new file, not in the ticket).
4. `tests/architecture/test_no_new_tuning_literals_in_decision_paths.py`.
5. `tests/tools/test_tuning_literal_scan.py`.
6. `docs/plans/test_architecture/design_principle_probes.md`: real counts and recorded limits.

## Package list
`from tools.test_architecture.name_switch_scan import SCAN`. No copy. A unit case checks that `tuning_literal_scan.SCAN is name_switch_scan.SCAN`. `REPORT_ONLY` is empty and is not read.

## What is found
- Constant: an UPPER_CASE name (leading `_` allowed) bound by `=` or an annotated assignment to an int or float literal, at module or class level. A leading `-` or `+` is part of the literal. `bool` is not a number.
- Compare: a number that is a direct operand of a comparison, or a member of a tuple, list or set operand, anywhere.
- `EXEMPT = frozenset({0, 1, -1, 2, 0.5, 100})`, module data named in the docstring (1.0 equals 1). It applies to compare literals only, so `BASE_WEIGHT = 1.0` is a row.
- Enum and Flag subclasses are skipped (Q1).

## Row identity
- Key: (file, symbol, value). Symbol for a constant: its qualified name (`Class.NAME` or `NAME`). For a compare literal: the enclosing qualified function or class, else `<module>`. Value compares by number, so 5 and 5.0 are one value.
- `count` is the number of sites with that key. Found more than the row counts, fewer, or none: fail.
- A renamed or moved symbol: the old row is stale and the new key has no row, so the test fails twice. A ruled row is edited to the new symbol and keeps its class. An `unruled` row is edited to the new symbol and adds `renamed_from: {file, symbol}`; it is accepted only when the baseline holds that old key with the same value and no smaller count, the old key is no longer found, and no other row claims it.
- A changed value is a stale row plus a new literal. A new value is never `unruled`.

## Telling a non-baseline `unruled` row apart
The test cannot use git (CI checkouts are shallow), so the baseline is a file. `tuning_literal_baseline.yaml` holds `baseline_sha` and every (file, symbol, value, count) found at it. The test pins the file's sha256 as a constant. An `unruled` row passes only when its key (or its `renamed_from` key) is in the baseline and its count is not above the baseline count. The baseline file never changes after this PR; changing it means also changing the pinned digest, which a reviewer sees. The allowlist header repeats the sha.

## Classes
- `unruled`: as above.
- `law`: `ledger_id` must be an `id` in `docs/parity_ledger/*.yaml`; a given id that is missing fails. With no `ledger_id`, `bible` (chapter and section) is required; the row is counted as a gap and passes.
- `move`: non-empty `ticket`.
- `not_tuning`: non-empty `reason`.
- Any other class, a duplicate key, or a missing field fails.
Every baseline row is `unruled`. This seat writes no ruling.

## Output
`python -m tools.test_architecture.tuning_literal_scan [--json]` prints the found rows. The test prints the count per class and the gap count (seen with `-s`; the CLI footer prints them too).

## Limits to record in the docstring and the plan page
The list in investigation.md. Also: the test cannot tell who wrote a ruling, or that a raised count on a ruled row is a new literal that inherits the ruling; review catches both.

## Row counts at the baseline
About 446 rows (246 constants, 200 compare rows) on c0d9f5d3f. Real figures and the baseline sha (the merge base with main at implementation time) go in the PR body.

## Questions for testing-planner
- Q1: skip Enum members? Recommended: yes. They are identifiers, and 55 rows would need a `not_tuning` ruling. Ticket Scope 1 read literally includes them.
- Q2: lower-case dataclass field defaults (453 sites) are outside the ticket. Recommended: record as a limit now and decide a follow-up later, not widen this ticket.
- Q3: the sixth file (frozen baseline) against the ticket's estimate of 5. Recommended: keep it.
