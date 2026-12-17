---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES
artifact_type: investigation
phase: inprogress
date: 2026-12-17
tags: [testing]
---

# investigation for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES

Read on origin/main `3699fa408`: `tools/test_architecture/name_switch_scan.py`, its test, its allowlist, and lane B's item 6 inventory (`6a8df6a39`, `git show`).

- Aliases: the real misses are a function-local `from src.core.enums import EntityRole as _ER` in `domains/adventure/scoring.py`.
- Ints: `role != 1` in `domains/cooperation/providers.py`; the same value at `providers.py:140` and `evaluators.py:195`.
- Tables: `world/creature_territory.py` keys are species `camp_spawn_kind` values, which are occupation labels with no row in `roles.yaml`.
- `world/occupation_config.py` is not a miss: its keys are `EntityRole` members, so main already reports and allowlists its three rows. The ticket's AC1 holds there with no new row.
- The test case `e.identity.role == 3` asserted that a number is not a name; this ticket reverses that, so the case moved to the positive side.
- `ruff` over the two Python files reports style findings; the code-health gate covers `src/` only. mypy on the scanner had two errors on main; both are fixed here (AC5).
