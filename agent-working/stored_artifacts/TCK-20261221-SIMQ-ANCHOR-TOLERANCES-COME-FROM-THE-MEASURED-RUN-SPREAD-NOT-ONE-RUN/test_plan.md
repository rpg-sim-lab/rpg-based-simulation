---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
artifact_type: test_plan
tags: [calibration, regression]
---

# Test Plan (written at close)

Kit: `/mnt/data2/rpg-measure/simq-repin/repin_test_kit_v1.sh` (host queue q266, head 704178991).

| Check | Verifies |
|---|---|
| proof 1 | every row `simq_reanchor --combined` does not hold equals the pin, except rows whose tolerance is under 3 sd |
| proof 2 | only pin values and status differ from a166462ad; metadata keys identical |
| calibrate | all 81 anchored keys run at offset 0 |
| pytest | every test file that reads `grade_anchors`, the corpus diversity test and `tests/unit/tools/test_simq_*.py`, `@slow` included |
