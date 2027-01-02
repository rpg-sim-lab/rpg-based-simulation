---
artifact_type: test_plan
ticket_id: TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
status: active
layer: ai
authority: P1
audience: agent
phase: open
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
The ten proofs of plan.md, each a real-kernel scene with one control in tests/mechanic_scenarios on tests/helpers/scenario.py, persons and other kinds.

## Unit tests
danger_cost (share, freshness, way, leading away, prey left out), price_land (sum capped at 80, the floor for a critical need), the closed-place helper (OCCUPIED left out), search rank.

## Runs
Three worlds, three seeds, main against the branch: deaths, hunger, stands over 1,000 ticks, errands, ms per tick.
