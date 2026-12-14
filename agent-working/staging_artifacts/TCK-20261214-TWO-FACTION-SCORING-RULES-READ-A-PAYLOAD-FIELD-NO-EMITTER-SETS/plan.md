---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: inprogress
date: 2026-12-14
tags: []
artifact_type: plan
---

# Plan

1. Red test: a real crossing through the shaper's own payload gives no `tension_active`.
2. `DEFEND_BORDER_TENSION` in `src/core/faction_thresholds.py`, read by the DEFEND_BORDER check and both emitters.
3. One shared helper in `src/observability/extraction/faction.py`; set `threshold_crossed` only on a crossing, so other payloads do not change.
4. Limits lines and contract wording; parity ledger entry if one covers this rule.
