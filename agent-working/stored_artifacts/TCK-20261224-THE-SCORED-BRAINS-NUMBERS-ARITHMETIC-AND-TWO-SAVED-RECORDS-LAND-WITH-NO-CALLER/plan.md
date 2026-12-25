---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER
artifact_type: plan
date: 2026-12-24
tags: [cognition]
---

# Implementation plan (child of slice 1)

The plan is the parent's `agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md` (v2.2), section "PR 1: data, arithmetic, records, no caller", steps 1.1 to 1.5. It is not repeated here.

## Deviations

- `score_scale_max(kind, rules)` takes the rules: the two score ceilings are `score_scale_goal` / `score_scale_adventure` in the data file, because new literals in `src/core` are refused by the tuning-literal scan and `intelligence.py` must not import the arithmetic in PR 1. The src constants stay where they are until PR 2.
- `BodyInputs.dread` is a 0 to 1 share; caution adds `dread_caution_max x dread`.
- `HeldAction.rank`: FLEE 0, KEEP_AWAY 1, STRIKE 2, EAT_HERE 3, lower wins a tie (the design says only "by rank").
- `docs/mechanics/content_usage_matrix.md` got the new family's row (a generated registry table, not Mechanics Bible text).
- `registries/mechanisms.yaml`: the entry `scored_decision` is `state: skeleton`, its summary saying not yet called.
