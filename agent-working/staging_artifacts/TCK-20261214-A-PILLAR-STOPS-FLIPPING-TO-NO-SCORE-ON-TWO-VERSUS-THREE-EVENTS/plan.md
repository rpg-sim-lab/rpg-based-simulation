---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
artifact_type: plan
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Plan

1. Count the pillar events near the line over the kept rows (done, investigation.md).
2. rpg-planner decides the rule; the owner is asked only if it changes design direction.
3. Implement with boundary tests (2, 3 and 4 events), then the one re-anchor of the held rows, measured on the main with #1128 and this change.
