---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
artifact_type: test_plan
date: 2026-12-24
tags: [combat, lifecycle]
---

# test_plan: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

| Rule | Test |
|---|---|
| the land takes the last health on a town tile: dead at 0 HP, HAZARD; one health more and the heal lands | kernel scenario, human and wolf, with control |
| every cause (hit, land, hunger, land + hunger, hit + land + hunger) against every heal | unit, 5 x 4, each with a control that has 1 HP more |
| natural healing on the tick of a fatal hit | unit, with control |
| the next hit is judged without the heal | unit |
| no near-death hardening for a body the losses kill | unit, with control |
| a loss that does not name itself | source check over every `hp_delta` writer, and a check that it sees one |
| a heal hides no hit from the death ledger | unit |

## Proof Plan

One real-kernel scenario, default flags, seed 42, through `run_with_control`. The new tests run on the code before the change too; the killed-body cases must fail there and the controls pass.
