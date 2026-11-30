---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE
artifact_type: investigation
tags: [combat, lifecycle]
---

# Investigation: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE

Written at close (2026-11-30): this ticket was a repro-only investigation, so the artifact records what was done and found; it was not written before the work.

Question: interaction_enforcement (src/engine/interaction.py) and interaction_routing (src/engine/pipeline_phases/interactions.py) read the tick-start state, so a body killed in the actions phase may complete its interaction in the same tick.

Evidence label: executed (rpg-implementer, main 6d7b8f93c, detached real worktree). Evidence: /mnt/data2/rpg-measure/kill_final_repro/ (scripts _common.py 784436d0, kill_final_interaction_repro.py 24895c5c, kill_final_paid_information_repro.py 23cd5f44; outputs out_interaction.json 38b609b8, out_paid_information.json b633a3514).

Result: the harvest completes for a body killed by a hit under Law 159's reset (src/engine/interaction.py:192): the herb goes to its corpse, node 3 to 2, coin 7 to 7, one KILL_REWARD (combat.py:222). No double. Row B resets (Law 159). Designer ruling 4487548b re-tags (A) to (B), post-M1; the skip rides in TCK-20261129-A-BODY-KILLED-EARLIER-IN-THE-ACTIONS-PASS-TAKES-NO-TURN (Scope item 5). GROUND_ITEM, CORPSE and CHEST rows not run.
