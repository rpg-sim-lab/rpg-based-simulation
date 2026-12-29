---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING
date: 2026-12-29
tags: []
---

# Test plan

- Unit: the later clock counts (blow in a long step, step then blow, both merge orders); refused blow = no swing; a skill's own swing; the load check of the numbers; "is walking" false in a swing and true in a long step.
- Scene, real kernel: wolf after a human, goblin after an orc; ticks of blows and steps, control with swing 0. A standing pair: same blow ticks as with swing 0.
- Slow scenes of combat and movement; mypy over changed files.
- A striker that is the target of a push-aside, and of a swap, in the tick of its blow: it stays. A striker that has not walked for long does not read as walking after its blow. Save and load in the middle of a swing.
- Load check: a skill swing longer than the quickest body's time between blows is refused.
