---
status: historical
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT
date: 2027-01-02
tags: []
---

# Test plan

- Unit: the price from the table rows, at full and at low health, unseen land, no place known, a running act pays for what is left; the tie at the winner floor; full project places; the capacity trims; the tile of a walk off taken up again; the event once.
- Real kernel, each with a control: a human leaves and stays off while a goblin does not leave; a hungry human eats on such land; a crossing for food does not turn back.
- Trace contract: `land_price` is written.
- Wide: unit, integration, architecture, tools, mechanic scenarios.

## Proof Plan
- level: unit rows and real-kernel scenes
- proof kind: failing first, with controls that differ in one thing
- oracle source: Bible ch04 "The Price Of Land" and "Leaving Land That Harms"
- expected effect: a body leaves land that harms it when nothing there is worth it
- selected commands: the two scene files, `tests/unit/ai/test_land_price.py`, `tests/unit/ai/test_leave_land.py`, `tests/unit/engine/test_land_cost.py`
