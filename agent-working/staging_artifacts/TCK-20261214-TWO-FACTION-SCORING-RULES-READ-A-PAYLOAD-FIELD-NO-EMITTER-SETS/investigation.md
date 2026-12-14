---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-TWO-FACTION-SCORING-RULES-READ-A-PAYLOAD-FIELD-NO-EMITTER-SETS
phase: inprogress
date: 2026-12-14
tags: []
artifact_type: investigation
---

# Investigation

- `FactionScorer` scores `tension_active` only when the payload has `threshold_crossed`; `FactionShaper` and the rollback extractor sent `faction_id` and `delta` only.
- Only ambient `tension_delta` reaches the event. Its one producer is `FactionAwarenessService` (+0.1 per RESOURCE_DEPLETED event in a faction's territory), one `FactionUpdate` per event, so one tick can carry several for one faction and the crossing must be tallied across them.
- The one code threshold on ambient tension is DEFEND_BORDER's `> 0.5` (`faction_decision.py`).
- `apply.py` adds the delta to the running faction state and clamps to [0, 1].
