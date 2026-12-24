---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN
artifact_type: investigation
date: 2026-12-24
tags: [combat, lifecycle]
---

# investigation: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

The actions pass checks liveness on the tick-start body, so a body killed earlier in the pass reached the legality check, was refused with `TARGET_INVALID` and counted. Its update already held the kill, so the outcome was right and only the counts were wrong.

Interaction enforcement and paid information also read the tick-start body: a body killed by a hit small enough not to interrupt it completed its harvest, and a killed seeker got its lead.

The movement phase already had the right check, private to its module.
