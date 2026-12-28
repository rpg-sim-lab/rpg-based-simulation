---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-HUNTER-WHOSE-QUARRY-LEAVES-ITS-REACH-STANDS-IDLE-UNTIL-ITS-NEXT-TURN
artifact_type: test_plan
date: 2026-12-26
tags: [combat]
---

# Test plan (written at close, from the tests as they stand)

| Claim | Proof | Recorded result |
|---|---|---|
| A hunter whose quarry walks out of reach decides again | `tests/mechanic_scenarios/test_a_hunter_whose_quarry_walks_off_goes_on.py` (wolf and spider go on; a guard decides again; control on the old rule) | with the shared runner, 8 passed at 3848068a6 |
| A target that did not leave reach on the previous tick does not wake the body | `tests/unit/engine/decision/test_fight_wakes.py` | units 3061 passed at 129e4a6af |
| No scenario regressed | `tests/mechanic_scenarios` | 600 passed at 129e4a6af; only the new scenario red on staging, fixed afterwards |
