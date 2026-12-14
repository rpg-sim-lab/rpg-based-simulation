---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
artifact_type: plan
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Plan

1. Code read: name the draws the runtime seed reaches (investigation.md).
2. Host job: rerun the 648 kept cells with a per-tick hash and draw counts (`/mnt/data2/rpg-measure/offset-traj/`, kit on an evidence branch, never in a main PR).
3. Report to rpg-planner: per-key distinct trajectories, first-divergence ticks, seeded draws. No recommendation before that report.
4. Recommendation: keep offsets, weight by distinct trajectories, or perturb earlier; say how the 103 held SimQ rows are scored in the one re-anchor.

No `src/` change. No change to the min_events rule.
