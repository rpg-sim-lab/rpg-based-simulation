---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END
artifact_type: investigation
tags: []
---
# Investigation

Written after the code was read and the first files were written, not before.

- `action_stopped` carries the act and the reason, not the target, and a normal end has no event. The review record (since the ticket before this one) carries each body's
  running action with its target, so the two together say what was tried again and what ran to its end. No event or payload changes.
- A body without needs is a species whose need profile has hunger and sleep "none" (`data/content/living/need_profiles.yaml`).
