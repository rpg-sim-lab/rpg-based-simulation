---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
artifact_type: test_plan
tags: []
date: 2026-12-25
phase: open
---

# Test plan

Real-kernel rows run on default flags on open ground far from any region edge. Every run needs a host slot.

## Rule (unit)

1. Enters below 0.70, not at 0.70; held at 0.75; left at 0.80; re-entry only below 0.70.
2. Held once however often it is settled; removed at death; never added to the dead.
3. `step_cost`: no state returns the tile cost unchanged (same float); one state multiplies; two take the slowest; an effect with no row (frozen) changes nothing.
4. Schema refuses: unknown measure or direction, thresholds in the wrong order or out of range, pace below 1, a duplicate id.

## Apply path

5. Enters and leaves on each route: blow, passive heal, starving drain, max-health change, level refill. One event each time.
6. Passive-heal exit on a tick where other bodies have updates and this one has none: the event still fires.
7. A body compiled hurt holds the state from the start; an unhurt one does not.
8. The read-only view keeps the effect.
9. No src module but `engine/body_states.py` builds a status effect or its update.

## Real kernel (the ticket's rows)

10. Full-health awake wolf, and human, each against a small plant eater: one blow, injured, flees, is caught. Control with `pace: 1.0`: gets away. If row 10 fails at 1.4, the distance per tick goes to rpg-designer before a number changes.
11. An injured hunter falls behind a healthy quarry.
12. Between 0.70 and 0.80 while healing: no flip; one leave at 0.80 and normal pace after.
13. A never-injured body travels the same distance in the same ticks as before the change.
14. An injured body that stands or eats is not hindered: its action happens on the same tick as a healthy body's; only steps cost more.
15. Injured swap and yield pay the slowed step.
16. The one-blow chase on a road, 10 tiles: about 14 ticks injured, 10 healthy.

## Data and persistence

17. A changed value changes the catalog fingerprint; the matrix row and usage line exist.
18. An old checkpoint loads; an unhurt world's state hash is unchanged.

## API

19. `conditions` lists the held kinds and is empty otherwise.
