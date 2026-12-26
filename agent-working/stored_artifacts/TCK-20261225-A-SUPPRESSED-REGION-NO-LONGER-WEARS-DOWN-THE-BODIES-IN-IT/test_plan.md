---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT
artifact_type: test_plan
phase: done
date: 2026-12-26
tags: []
---

# Test plan

| Criterion | Test |
|---|---|
| stats as outside; control = main | the new real-kernel scenario, run on the branch and on main's code |
| gate still refuses | the existing gate unit tests |
| equal state hash | 600 ticks of one ordinary world, branch against main |

## Proof Plan
- level: real kernel.
- proof kind: behaviour assertions per tick; state hash comparison.
- oracle source: the same world with suppression off; main's code.
- expected effect: values equal the control on the branch and differ on main; hashes equal.
- selected commands: `pytest tests/mechanic_scenarios/test_a_suppressed_region_wears_down_nobody_through_kernel.py tests/unit/world/test_suppression.py tests/unit/world/test_regional_consequences.py tests/unit/combat/test_combat_rejection_cases.py`
