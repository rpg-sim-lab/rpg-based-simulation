---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN
artifact_type: test_plan
date: 2026-12-24
tags: [combat, lifecycle]
---

# test_plan: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

| Rule | Test | On the code before |
|---|---|---|
| no turn, no rejection for the killed body; the late living attacker's rejection still counted | kernel scenario, human and wolf victim | fails for both (two rejections instead of one) |
| the same row, only the victim's health differs: it survives and takes its turn | control | passes on both |
| no harvest for a killed body, a completed one for a survivor | unit | the first fails |
| no lead for a killed seeker, one for a survivor | unit | the first fails |

## Proof Plan

One real-kernel scenario, default flags, seed 42, with a control through `run_with_control`, two kinds of victim.
