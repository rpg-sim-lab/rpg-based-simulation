---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY
artifact_type: investigation
tags: [combat]
---

# Investigation: why a blocked chaser steps away

By reading, unless marked.

- Chaser (20,1), quarry (19,0), a body on (20,0). The greedy step is (20,0) (a tie takes the y axis) and is refused. `_find_sidestep` offers (21,1) and (19,1) and sorts by hostiles beside the tile, then distance. (19,1) touches the quarry, so (21,1) wins. From (21,1) the greedy step is (20,1) again.
- The oscillation replan does not always break the loop. It runs on the fourth repeat, from whichever tile the chaser then stands on. From (20,1) its ring gives (19,1), beside the quarry. From (21,1), which is the case for a chaser that came along the row from (21,0), it gives (21,0) and the loop restarts. So the outcome depends on where the chaser entered.
- Executed by others: step 21 trace (scored-brain branch, with a town) reached the quarry only at t28; `rpg-measure/no-town/out_probe1/strike_probe_head.out` shows the swing with no town.
