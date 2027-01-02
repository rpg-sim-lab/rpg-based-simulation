---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
artifact_type: investigation
date: 2027-01-02
tags: []
---

# Investigation

Scenes on head 25f31aec1, real kernel, compiled `frontier_living_world` bodies, one wolf (hunger as named) and prey placed by hand.

| Scene | Seen |
|---|---|
| Small plant eater at 14 tiles, wolf at hunger 60 and 90 | Perceived, judged as prey it can beat. No hunt; from tick 16 it searches and walks away from it. |
| The same at 9 | Hunts at tick 5. |
| Both 10-tile limits raised by hand, prey at 14 | Takes the hunt at tick 16 and stands still until the prey is out of sight at tick 36. Cause (design review, traced): the hunt is written after that tick's turn and the body waits ten ticks; `sights_a_fight` wakes it early only for what is within 10. Widened by hand to 20, the wolf sets out at about tick 6 and catches up. |
| The same, goblin with two companions at 14 | Judged as beatable: the companions are not counted. |
| Hunt on a prey at 12 or 9, another at 4 | Keeps the farther one. |
| Worn wolf and equal goblin; whole wolf and equal person, hunger 95 | No attack. |
| Prey taken out of sight during a hunt | The search starts near its own place, never goes to where the prey was. |
| Goblin carcass holding only a travel ration at 6, live prey at 8 | Goes to the carcass and stands there trying to eat from tick 20 to the end at 90. An empty carcass: hunts at tick 5. |

Other tickets of the area were checked once: see the list in the pull request text. Kept open because they have another core: the quarry that takes its step while the hunter swings, several sites that ask for hostility, the crowd at gates, the distance bound of hunger's side ways, waking beside prey, kinds dying out, hunting in a pack. Waiting for the eating action: one portion, then it leaves.

## Design-fit review, 2027-01-02

FITS WITH CHANGES on f6547ba47. Taken in full: no walk and no change of the danger reading, the early waking instead; the reach from the settings; one function for huntable prey; the neutral class name and its own forgetting; marks older than the sighting do not count; the diet test in the starving rule; the prey class as its own commit, passed by both callers.
