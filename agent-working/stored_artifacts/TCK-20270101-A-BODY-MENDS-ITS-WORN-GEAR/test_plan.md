---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
artifact_type: test_plan
tags: []
---

# Test plan: a body mends its worn gear

## Acceptance Criteria Map
| AC from ticket | Step(s) | Test |
|---|---|---|
| Two kinds walk, stand 40, sword 100, 28 coins | 3, 4, 5 | scene file |
| Controls: 60, no coin, hit at 20, rusted 5 | 2 to 5 | scene file, `test_mending.py` |
| Every length, price and limit a value; a wrong one names its row | 2 | `test_mend_settings.py`, `test_action_rows.py` |
| Watch: pieces a day, pieces at 0, second visits | 6 | daily report tests |

## Older tests that will change
| Test | Why |
|---|---|
| `unit/resource/test_durability_repair.py` `test_repair_cost_calculation` | old price, done in one tick |
| `unit/resource/test_rewards_repair_and_fees.py`, three repair tests | call `execute_repair`, which goes; expect 25 coins and a set to 100 |
| `unit/world/test_building_services_land_with_their_action.py:106` | repair no longer lands with its action |
| `mechanic_scenarios/test_act_proposal_services_once_through_the_real_tick.py:67` | 30 coins in one tick; then 24 for 40 to 100, after 40 ticks |
| `unit/content/test_gear_settings.py` | a second option |
| `architecture/test_no_new_hardcoded_gameplay_truth.py:66` | look only: `repair_kit` leaves the code |

## Checks before the PR
All scenes, the integration list, units with architecture, one SimQ sample, the daily report tests.
