---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER
phase: done
date: 2026-12-24
artifact_type: investigation
tags: [combat]
---

# TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER: investigation

Written at close.

On main 3bafb548b `ObservabilityEventEnvelope` had no `target_id`; `SimulationEvent` has one. `EventRecorder` queues envelopes and writes each from a fixed key list, so the target was dropped before the writer. Readers of the file are listed in the ticket Implementation Notes.
