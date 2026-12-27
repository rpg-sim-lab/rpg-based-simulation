---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR
artifact_type: investigation
date: 2026-12-27
tags: []
---

# Design-fit review, 2026-12-27 (architecture-reviewer, by reading main 1e02979e1; nothing run)

Verdict on plan v1: OWNER_DECISION on one point (a ban on draining ground can stop sleep), sent to rpg-designer. Coupling: none. No new record, field or schema change.

Findings, all taken into plan v2: the drain is per region and its per-tick value flickers; an import cycle and a layer break; sleepers would be moved; home range, given-up tiles and the 5-body cap were missing; the material blocker, the resumed record, the adventure recover target, the travel in the sleep pull and the last step of the walk were left out; reuse `leave_tile`'s search.

No break found in interruption, waking, the scheduler, the sleep ledger, walk ownership or the state schema.
