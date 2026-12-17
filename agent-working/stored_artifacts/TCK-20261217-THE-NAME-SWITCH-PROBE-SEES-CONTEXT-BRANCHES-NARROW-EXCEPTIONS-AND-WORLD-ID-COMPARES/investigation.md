---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES
artifact_type: investigation
phase: done
date: 2026-12-17
tags: [testing]
---

# investigation for TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-CONTEXT-BRANCHES-NARROW-EXCEPTIONS-AND-WORLD-ID-COMPARES

Measured on main 619c57d48 with a parse-only scan.

- `tools/test_architecture/name_switch_scan.py` already classifies packages, holds rulings and runs the stale-row ratchet, so the shapes are added to it.
- 36 `if` / ternary tests in the gating packages mention a context word; most pass `night` on as an argument.
- The predicate call `is_night(t)` and `ctx.get("night")` are how two real branches are spelt (`known_places.search_probe`, `PerceptionGate.can_perceive`), so a name-or-attribute rule
  alone would miss them. Both spellings count.
- Thresholds are mostly tuned values from settings, not literals, so any ordering compare counts as a threshold.
- No gating package holds a world or scenario id literal (checked by a grep of the same ids), so `world_id` starts with no rows.
