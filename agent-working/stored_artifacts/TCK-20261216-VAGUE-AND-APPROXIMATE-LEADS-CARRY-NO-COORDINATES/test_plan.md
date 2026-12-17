---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
tags: []
---

# test_plan: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES

- New: tests/unit/engine/test_leads_without_coordinates.py (rule at every writer and demotion, static writer scan, guild, walk/look/mark/expiry/re-take-up, F2, true column read-only).
- Changed: the true-map allowlist (S3_LEADS rows reclassified, four new rows).
- S9: affected unit and integration dirs, tests/mechanic_scenarios including @slow, tests/architecture, mypy with a fresh cache, code-health gate; twin state hash on the gate worlds with any difference explained by reader; veins per guild region; search counts per world; hunger rows and starvation split.
