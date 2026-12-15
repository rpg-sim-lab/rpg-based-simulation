---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN
phase: done
date: 2026-12-16
tags: []
---

# Test plan: TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN

Written at close (2026-12-16), as run (host run q63, reseed_check_v1.sh dc2e2f51, head e742aefd9, main 9e5e06b1d; every step selected = accounted).

1. alone: the slow test alone with `--resource-budget large`: 1 passed (s42, 9.9 s).
2. control (not vacuous): a scratch copy of the head archive with `CORPUS_DEFEAT_WINDOW = 50`, never committed. It must fail with the per-seed message. Result: rc 1, "expected at least one terminal DEFEAT within 50 ticks in one of the seeds (42, 43, 44, 45, 46); first DEFEAT tick by seed: s42 none, s43 none, s44 none, s45 none, s46 none".
3. tests/mechanic_scenarios not slow: 244 selected = 241 passed + 2 xfailed + 1 xpassed. Slow (owner #1093 7709730784): 1 selected, 1 passed (244 deselected; the defeat test is the only @slow test there).
4. tools_known: tests/unit/tools/test_slow_regression_report.py, test_known_reds.py, test_slow_regression_report_golden.py, test_rpg_gate_cognition.py and tests/static/test_ci_slow_workflow_shape.py: 184 passed.
5. Red ids: 0 (so no rerun against main). Record asserts covered: death_reason "DEFEAT", death_tick inside the window, inactive and not alive; the residue assertion on the final state of the seed that recorded the DEFEAT.
