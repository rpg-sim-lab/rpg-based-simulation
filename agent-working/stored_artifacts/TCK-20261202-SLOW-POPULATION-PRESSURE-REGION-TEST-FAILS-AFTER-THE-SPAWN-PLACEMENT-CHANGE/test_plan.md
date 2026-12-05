---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE
artifact_type: test_plan
---
# Test plan: population-pressure fixture
Written at close (2026-12-05) by rpg-implementer-3; the runs below were planned with rpg-planner before they ran (chain /mnt/data2/rpg-measure/test_edits_1212/chain.sh sha256 961a676a) and their results are in the ticket's Test Summary.

| id | check | pass | result (executed 2026-12-05, head af7c7b87a) |
|---|---|---|---|
| T1 | the edited test alone, slow markers included (chain `combined target`) | passes, 1 child | passed |
| T2 | tests/unit, tests/integration, tests/mechanic_scenarios, tests/tools, not slow (chain `combined full`) | no red except known ones | one known red (test_live_anomaly_worker::test_worker_lifecycle_in_process) and the branch's own registry drift, fixed in the close commit |
| T3 | mypy gate | 0 new errors | 0 new errors |
