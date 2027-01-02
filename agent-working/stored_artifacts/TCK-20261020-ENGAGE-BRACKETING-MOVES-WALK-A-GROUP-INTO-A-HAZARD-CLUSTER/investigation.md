---
status: historical
layer: strategy
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER
date: 2027-01-02
tags: []
---

# Investigation

- The harm at the cluster was `old_mine`/`bandit_road`, level 2 natural land. It took 20 health a tick then. Today level 2 takes the whole health in about 600 ticks, so the eight-tick deaths of the ticket cannot happen any more; the step is a loss for nothing, not a death trap.
- By reading, then shown in a real-kernel scene on the code before the change: a human of a group stepped from harmless ground to (21, 31) on level 2 land while bracketing. `PositioningService` picks the bracketing place, the point to intercept at and cover with no look at the land; the group's gathering point is the same.
- The goal of the fight as a whole already pays for the land at the enemy.
- **Second finding (a group fights on after its leader left):** no change needed today. Every body now chooses its own fight and weighs it again at each decision (`src/engine/decision`); the group's shared target only orders equal targets of a defence (`target_score` in `tactical.py`); it starts or keeps no fight. By reading, not run.
