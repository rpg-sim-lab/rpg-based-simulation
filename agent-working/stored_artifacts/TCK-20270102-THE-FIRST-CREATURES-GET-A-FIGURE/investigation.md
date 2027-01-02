---
status: historical
layer: architecture
authority: P2
audience: agent
artifact_type: investigation
phase: done
date: 2027-01-02
ticket_id: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE
tags: [architecture, rendering]
---

# Investigation: TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE

- `small_plant_eater` grazes wild land and runs from a meat-eater (docs/world_rules/life-body/survival-needs.md): drawn as a hare. `undead` is drawn as a skeleton.
- A figure fills the width of its tile; the 2 px margin of icons does not apply, so `touches_edge` is allowed.
- One colour is outside `icons-v1`: skin `#dba67c`, used by the human only. The palette file is the exact output of its derivation and stays as it is.
- Any registry edit makes rc-0012 unexportable until the next release, so the registry edit and rc-0013 go into one PR.

## Recognition without colour (two fresh readers per round)
| Figure | Answers | Sure (0 to 100) |
|---|---|---|
| human | man / villager; person / villager | 93; 90 |
| goblin | goblin; goblin | 80; 75 |
| undead | skeleton; skeleton | 99; 97 |
| spider, redrawn | spider; spider | 95; 90 |
| wolf, redrawn | wolf; wolf | 80; 82 |
| small_plant_eater, tail moved in | rabbit; rabbit | 98; 97 |

Before the redraw the spider had 80 and 70, the wolf 70 and 65. After the last round the wolf got a dark eye pixel and a dark line before the tail, and the spider moved down to the foot line; not read again.
Limit: at real size (one screen pixel per picture pixel) the readers would not name spider and wolf with confidence.
