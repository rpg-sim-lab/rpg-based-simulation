---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT
artifact_type: test_plan
tags: [cognition]
---

# Test plan — TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT

Written at implementation. Nothing below had been run when it was written; CI is the first run.

| Case | File |
|---|---|
| Each town goal with and without a town; an explicit `(0.0, 0.0)` still reads as a town | tests/unit/ai/test_a_world_with_no_town_has_no_town_goal.py |
| First blocker that has a place | same |
| No rest beside a threat at 30 and 45 hp; an inn stays a way | same |
| Regroup only where there is a town; town helpers name no place; a town-less world compiles to None | same |
| Adventure RECOVER and ASK_INFORMATION with no inn, no town, a threat | tests/unit/ai/goals/test_adventure_goal_scorer.py |
| No regroup in the fused strategic pass with no town | tests/unit/strategic/test_fused_strategic_pass_fast_path_characterisation.py |
| Real kernel: a person and a wolf, hurt beside a foe, hungry with a full bag, calm at 30 and 45 percent; control with a town | tests/mechanic_scenarios/test_a_world_with_no_town_sends_nobody_to_town.py |

Regression: CI's full tiers. The four town-less worlds change behaviour, so their scenarios, rendering and SimQ grade tests are the ones to read first.

Not covered: no SimQ sample or full-world run before merge (#1093 8024911069).
