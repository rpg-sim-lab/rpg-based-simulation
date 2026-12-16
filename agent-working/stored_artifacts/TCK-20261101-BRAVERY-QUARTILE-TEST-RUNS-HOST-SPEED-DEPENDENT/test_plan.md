---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT
phase: open
date: 2026-12-16
tags: []
artifact_type: test_plan
---

# Test plan (written at close, 2026-12-16)

| Check | Result (kit q62) |
|---|---|
| Probe digests idle / load1 / load2 / hash seed 7 equal | 4 of 4 equal |
| Ratio at or above 1.5x | 1.6316x |
| tests/integration/scenarios in file order, slow and extra_slow included, --resource-budget large | 188 collected: 185 passed, 2 skipped, 1 xpassed, 0 INTERNALERROR |
| test_bravery_quartile_combat_rate_2x and test_bravery_quartile_skips_loudly_below_min_qualifying_seeds | both PASSED |
| tests/architecture + tests/unit/tools/test_known_reds.py + test_slow_regression_report.py | 415 collected, 415 passed |
| ruff new rows against main; code-health | 0; OK |
| mypy | not run: test file and a YAML list only, no src/ |

The skips (test_blocker_penalty_not_near_binary, test_crafting_chain_completes) and the xpass (test_quest_starts_in_urban_political) are outside this change.
