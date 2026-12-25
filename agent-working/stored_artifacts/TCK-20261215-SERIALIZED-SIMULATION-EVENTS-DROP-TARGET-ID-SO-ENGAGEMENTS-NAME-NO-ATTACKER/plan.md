---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER
phase: done
date: 2026-12-24
artifact_type: plan
tags: [combat]
---

# TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER: plan

Written at close.

1. Add `target_id` to the envelope and copy it from the event.
2. Write the key only when set, so other rows keep their bytes.
3. Pass it to the stream publish.
4. One doc paragraph naming the sides of the engagement events.
