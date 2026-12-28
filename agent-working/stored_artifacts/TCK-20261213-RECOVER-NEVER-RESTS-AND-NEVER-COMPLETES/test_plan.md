---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Test plan

## Real-kernel scenarios (control: main), staged outside town tiles
- A person at an inn it pays and a non-person kind resting in the open each heal faster than on main.
- The bed is paid once and gives its health once.
- A foe comes near: the rest ends and the body decides.
- A body at 75% health does not start recovering.
- A body that starts at 65% ends at 80%, not at 75%.
- A blow that lands wakes the holder on the next tick; a hurt body whose hunger presses leaves to eat.
- A woken body that still chooses recover keeps its bed and is not charged again.
- The project completes at the line and does not start again at once.
- Sleep debt rises as for an idle body; sleep measures do not count the rest.

## Unit
- The lodger stay rule keeps a convalescing body and puts out one whose rest ended.
- A save with a running recover project ends by the new lines.

## Proof Plan
level: real kernel. proof kind: scenario with control plus unit. oracle source: the designer's ruling in the ticket. expected effect: 65% to 80% health in about 720 ticks. selected commands: the scenario file and the touched unit files.
