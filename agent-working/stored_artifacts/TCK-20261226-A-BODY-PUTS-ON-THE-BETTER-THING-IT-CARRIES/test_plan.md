---
status: active
layer: strategy
authority: P1
artifact_type: test_plan
audience: agent
ticket_id: TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES: Test plan

## Proof Plan
| Claim | Proof | Level |
|---|---|---|
| A guard and a goblin wear the better thing and hit harder; item count equal; a worse one changes nothing | `test_a_body_puts_on_the_better_thing_it_carries.py`, real kernel, default flags | scenario |
| Without something better to wear, nothing moves | the control arm of the same file | control |
| Choice, one per turn, no swap between equals, broken slot, who can | `test_wear.py` | unit |
| Ownership refused at apply; slot cleared when the item leaves the bag | `test_wear.py` | unit |
| Every archetype gets its start values back after take-off or breakage | `test_wear.py`, one case per archetype | unit |
| Meal first; no change of clothes in a fight | `test_wear.py`, through the tactical pass | unit |
| Nothing else moves | kit: architecture, unit domains, mechanic scenarios, mypy, health, imports | suite |

Watch after merge: guards killed and killed by guards.
