---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN
artifact_type: plan
date: 2026-12-24
tags: [combat, lifecycle]
---

# plan: TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN

1. Move the movement phase's dead-this-tick check to a shared engine module, unchanged.
2. Actions pass: an actor dead or inactive in the sliding state is skipped before legality; its queued task is emptied; no rejection.
3. Interaction enforcement: such a body's interaction is reset, without the `INTERACTION_RESET` count.
4. Paid information: such a body is skipped.
5. Chapter 02, A Kill Is Final Within The Tick.

No skipped counter: nobody would read it. No edit of the divergence list or the parity ledger.
