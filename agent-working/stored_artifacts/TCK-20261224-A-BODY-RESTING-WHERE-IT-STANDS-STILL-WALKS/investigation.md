---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS
artifact_type: investigation
tags: []
---

# Investigation: who walks a rest-here body (inspected, not run)

- A sleep or recover goal with no bed names `rest_here` and the body's tile at creation.
- Strategic pass: the fast path leaves for the slow path when the stored navigation target differs from that tile; the project branch then writes it as the target; a body carrying items with no target set is sent to town.
- The material-blocker walk does not look at the current project.
- Tactical reach step: the id does not parse, so the recorded tile is used and walked to.
- The re-pointing code moves a current record to the body's tile when the goal is re-evaluated, which can hide the walk on those ticks; the control of the kernel scenario settles whether a real tick walks.
