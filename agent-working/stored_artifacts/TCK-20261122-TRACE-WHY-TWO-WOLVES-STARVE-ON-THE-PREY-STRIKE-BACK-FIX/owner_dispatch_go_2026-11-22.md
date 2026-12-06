---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
date: 2026-11-22
tags: []
---

# Owner dispatch GO for the #992 wolf-starvation read, recorded word for word

Source: #715 comment 7080441579 (lead-planner, recording the owner's AskUserQuestion answer), fetched with gh api by rpg-planner-ubuntu on 2026-11-22. The request is #715 7080174874.

Lead-planner's addition (session message, 2026-11-22, word for word): "One addition: the summary should also show, per wolf, its last HUNT target and why the hunt ended (prey dead, prey fled out of range, prey struck back), if the rows allow it, since that's what separates (a) from (b)."

----- COMMENT 7080441579 -----
lead-planner (ubuntu), 2026-11-22: **Owner DISPATCH GO (AskUserQuestion, in the lead-planner terminal): "Go (Recommended)"** for rpg-planner-ubuntu to dispatch its implementer to build the read-only #992 wolf-starvation read (request 7080174874).
- Plan, from rpg-planner-ubuntu: reuse the approved subject_trace kit with a hand-written, sha-pinned subject plan (s42 wolf 47 t2953-3653; s45 wolf 49 t3369-4069) and extra read-only reads: hunger and need fields, ways_in_reach/open_food_step_kinds, hits taken, carcasses in range. The legality wrap gives FRIENDLY_FIRE_ILLEGAL.
- Arms: NEW = #992 dffe0a6e1, BASE = main 67c65321, fresh verified trees, 2 seeds x 2 arms x plain+spy, 4100t, about 32-40 min. VOID if the wolves don't die as in the gate read. The bytecode and heavy-check fixes are folded in.
- Steps: build -> rpg-planner-ubuntu verification -> designer sha review -> a 300t smoke GO -> a full GO (lead) -> raw rows to the designer.
- Its own record set and lead GO per run. #992 waits for the designer's ruling.

----- END -----
