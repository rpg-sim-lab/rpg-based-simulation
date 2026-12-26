---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN
phase: inprogress
date: 2026-12-26
tags: []
---

# Investigation

The join scorer has no capacity check, and the check after the pick returned an empty update, so a full body chose the join, started nothing and did not go back to paused work (read, then shown by the scene row on the unchanged source). No gate-world count was made.
