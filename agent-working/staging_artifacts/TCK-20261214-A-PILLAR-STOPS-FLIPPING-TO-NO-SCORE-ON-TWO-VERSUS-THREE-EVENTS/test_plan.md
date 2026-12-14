---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
artifact_type: test_plan
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Test plan

Step 1 changes no code: its check is the pinned input shas and the script's own stop conditions (every run exit 0, nine samples per cell).
Step 3 adds boundary tests at 2, 3 and 4 events for whatever rule is chosen; each pytest run waits for rpg-planner's host GO.
