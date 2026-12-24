---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD
artifact_type: investigation
tags: []
---

# Investigation (written at close)

- Source read and real-kernel probes: a woken lodger chose a hunger project, but its walk step left the held REST task standing. It counted as resting and its destination was stripped, so it never left the bed. The same held step moved sleepers: on main, 73 moves while a body held SLEEP or REST, written by the objective walk.
- The woken body also ran the in-place survival rest, which replaced the paid bed rest; a body with no gold was refused and evicted. Seen only on this branch.
- The bed rest a lodger holds was started again by each later decision (`_continue_lodged_rest`), and each new start was charged. Main does this too (30 gold to 0 in 30 ticks, inn and home).
- The fix for that charge first sat at the lodged re-issue and was too wide (an unserved rest must still be issued); it now sits at building arrival and needs a served rest.
- A rule that ends sleep for a search as well made a goblin with no known food collapse 27 times in 1,000 ticks; with the search keeping sleep, 0.
