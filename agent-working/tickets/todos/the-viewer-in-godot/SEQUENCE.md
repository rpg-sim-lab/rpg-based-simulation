# The viewer in Godot: a recorded run can be watched (P1)

Epic: TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT. Tickets 1 and 2 are done (#1567). Ticket 3 is done, for Windows (rpg-private#2 8307454578); 4, the bigger world, 5, 6 and 7 are done too, in one delivery (rpg-private#2 8308283125). Left: 8 and 9, when their facts are recorded. One after the other, one commit per ticket:

| # | Ticket | Part | Then one can see |
|---|---|---|---|
| 1 | TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN | core | nothing yet; map and HUD both stand on it |
| 2 | TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE | map | the world moving |
| 3 | TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER | both | the same on the owner's computer |
| 4 | TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS | HUD | who a creature is |
| 5 | TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK | map | where something happens |
| 6 | TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK | HUD | what happened, and who did it |
| 7 | TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO | HUD | who grows, who dies out |
| 8 | TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING | map | actions and bars |
| 9 | TCK-20270102-THE-HUD-SHOWS-EVERYTHING-KNOWN-ABOUT-A-CREATURE | HUD | everything about a creature |

8 waits for TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION; 9 in parts for it and for TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA (both RPG side). They move forward when the fields are there. Nothing waits for art.

Added 2027-01-02: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD. It must be done before the bigger map (rpg-private#2 8306991428) is in the recorded runs; it comes after 4 and before 5, before more is drawn on the map.
