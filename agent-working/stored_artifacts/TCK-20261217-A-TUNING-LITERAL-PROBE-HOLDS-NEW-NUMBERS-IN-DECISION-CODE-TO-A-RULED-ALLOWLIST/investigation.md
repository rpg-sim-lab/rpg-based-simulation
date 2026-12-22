---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST
artifact_type: investigation
phase: done
date: 2026-12-22
tags: [testing]
---

# investigation for TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST

Parse-only AST counts over `name_switch_scan.SCAN` (15 packages), no `src` import, main c0d9f5d3f, 2026-12-22. These come from a throwaway prototype, not the scan to be built; the PR body gives the real counts.

| shape | sites | rows (file, symbol, value) | files |
|---|---|---|---|
| module-level UPPER_CASE number | 175 | 175 | |
| class-level UPPER_CASE number, not an Enum | 71 | 71 | |
| Enum members with a number (class-level UPPER_CASE too) | 55 | 55 | |
| compare literal outside the exempt set | 230 | 200 | 92 |

- Baseline rows without Enum members: 446. With them: 501.
- The ticket's estimate (about 170 constants) matches the module-level count alone. It did not count class-level constants.
- Enum members with numbers are in `Domain`, `MovementIntention`, `EntityRole`, `ActionType`, `Faction`, `Direction`, `RuntimeMode`, `QuestStatus`, `ReplayMode`, `ActionStyle` and others. They are identifiers.
- No (file, symbol, value) key is both a constant and a compare literal.

Numbers the ticket's two shapes do not see (limits, not scanned):
- 453 lower-case class field defaults (dataclass fields) with a number;
- 43 function argument defaults other than 0 and 1;
- 32 UPPER_CASE dict, tuple, list or set constants that hold numbers;
- float literals in arithmetic (ticket: out of scope), and numbers passed to calls (`max(0.3, x)`).

The first of these is large: a new tunable added as a dataclass field passes the probe. It is raised to testing-planner as question Q2 in the plan.

Reuse: `name_switch_scan.SCAN` (imported), the allowlist and ratchet shape of `test_no_name_switches_in_decision_paths.py`. Package classification is already held by that test, so the new scan does not repeat it. CI runs `tests/architecture` and `tests/tools` in `test.yml`. No duplicate tool exists (search_docs, graphify, grep for `name_switch_scan`).
