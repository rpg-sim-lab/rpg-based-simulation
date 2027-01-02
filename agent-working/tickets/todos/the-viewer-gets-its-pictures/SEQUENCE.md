# The viewer gets its pictures (P1)

What the asset store adds for the Godot viewer (ADR D26; viewer_wiring_plan.md section 4, asset batch 1). One commit per ticket.

| # | Ticket | Waits for |
|---|---|---|
| 1 | TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES | in work (rpg-private#2 8304576590) |
| 2 | TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS | in work (rpg-private#2 8304576590) |
| 3 | TCK-20270102-THE-FIRST-CREATURES-GET-A-FIGURE | the owner orders real art |
| 4 | TCK-20270102-FIGHTS-DEATHS-AND-ACTIONS-GET-A-PICTURE | the owner orders real art |

1 and 2 need no art and no release, and the viewer's map ticket reads both. 3 and 4 go into one new release when they are ordered together. Nothing in the viewer waits for 3 or 4: it draws stand-ins. Animation (TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY) comes before step 2 of the viewer and needs its own decision.
