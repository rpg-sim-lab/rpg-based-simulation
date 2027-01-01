---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
date: 2027-01-01
tags: [determinism]
---

# Test plan

The list is "Tests" in `plan.md`. In short: one scene file on the real kernel, a hurt body on a town tile against its twin outside, equal gain over the same ticks, for a person and a non-person kind, awake and resting, friend and enemy of the town, and two town cadences. The same file must fail before the deletion. A moved pin is re-recorded only after its first differing tick is shown to be a hurt body on a town tile.
