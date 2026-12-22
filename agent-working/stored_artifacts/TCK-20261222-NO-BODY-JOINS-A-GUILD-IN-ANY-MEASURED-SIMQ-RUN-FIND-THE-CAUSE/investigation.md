---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE
artifact_type: investigation
tags: []
---

# Investigation

Findings, counts, corrections and open points are in the ticket's Implementation Notes (reading pass and runs, 2026-12-22); they are not repeated here.

The probe wraps `route_live_record`, `has_project_capacity` and `evaluate_project_switch` in `src/systems/strategic_systems/intelligence.py`, each returning the real value, and reads the goal-choice trace slot. It and its outputs are in /data/vboxuser/guild-join-probe/ (not in the repo).
