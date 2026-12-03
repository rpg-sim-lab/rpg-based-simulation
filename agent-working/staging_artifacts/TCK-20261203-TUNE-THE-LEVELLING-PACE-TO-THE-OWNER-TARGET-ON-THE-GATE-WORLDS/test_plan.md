---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS
artifact_type: test_plan
tags: [progression, calibration]
---

# Test plan: levelling pace (levelling step 3)

Data-only ticket: no new src, so no new unit tests. The proof is the measurement (plan.md sections 4-7) plus the existing bars staying green.

## 1. The measurement (AC 2, AC 3)
- I0 and each tuning iteration: the 15 gate cells through the kit (plan.md section 7), each run under its own S9 and a HOST GO.
- Per cell, the table AC 2 asks for: bodies that fought; fighting survivors and the share with combat XP > 0; the active fighter's and the top-XP body's
  tick of reaching each level; the max level; the count at level 5 or above (at any tick). Plus the distributions behind the bands: fights survived per
  body (p50, p90, max), blow gaps inside one fight (p50, p90, p95, p99, max), closes by cause, re-opens within 60 t, and time-to-level-3 over
  time-to-level-2 per active fighter (the F3 check).
- Verdicts B1-B4 printed by the tabulator, per band, with the judged-cell set.
- Untraced XP (the AC 6 trace) must be 0 in every cell of every iteration; a non-zero count is a stop.
- Kit checks before I0: a control cut from a real cell JSON, and one mutant per band that flips that band (plan.md section 7).

## 2. Existing tests on the final values (AC 4), under a HOST GO, one chain script
- The correctness bar: tests/unit/progression/test_fight_xp_correctness_bar.py.
- The step 2 scope: tests/unit/progression, tests/unit/quest, tests/unit/combat, tests/unit/engine, tests/unit/kernel, tests/unit/observability,
  tests/integration/pipeline, the 11 combat/XP mechanic scenes, tests/unit/content and tests/integration/content, tests/unit/social and
  tests/integration/domains/cooperation, tests/unit/tools/test_mechanism_registry_completeness_check.py, tests/architecture.
- **tests/tools as a whole** (added after #1052's CI red).
- mypy_gate (count line or STOP) and code-health with the row compare against main. No code-health raise is expected (data-only).
- All with `-m "not slow and not extra_slow"`, frozen venv, 3G cap, busy_gate per step.

## 3. Expected expectation moves (owner ask O1; nothing edited before the owner answers)
Candidates from investigation.md F8. With new fight_xp_base / kill_xp_bonus / fight_quiet_ticks these lines move: the first-guess pins (2 tests), the
kill-table and fight-grant literals in test_combat_xp.py, the 30 / 23 / 68 / 7 literals in the combat tests and mechanic scenes, test_fight_record.py
grant amounts that are literals, and the three extractor-fixture rows (a regen through the fixture's own run_kernel_scenario, as step 2's E3).
The chain on the final values gives the exact list (test id, line, old -> new); that list goes to the owner as one ask, with option (i) update the literals
(recommended) or (ii) read the data. Approved but unneeded items are reported as unused.

## 4. The gate (O3)
- After the PR's CI: the rpg gate workflow on the final head (full sha), through rpg-planner and the lead. Its rows are information for the pace; a crossed
  stop line, or a wish to make the tuned pace the reference, is an owner re-baseline ask.

## 5. Not tested here
Combat balance and reach numbers (owner 11-26: information only). The curve's shape beyond level 5. Worlds outside the gate's 15 cells.
