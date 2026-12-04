---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE
artifact_type: test_plan
tags: [combat, lifecycle]
---

# Test plan: TCK-20261130-A-BODY-KILLED-THIS-TICK-MAY-STILL-INTERACT-AT-A-NODE-ITEM-OR-CORPSE

Written at close (2026-11-30): this ticket was a repro-only investigation, so the artifact records what was done and found; it was not written before the work.

Method: Scripted tick: a body on a herb node (progress 9, delta 1). Rows A (hand-made lethal update, damage 1 on hp 1), B (damage 50 on hp 40, over Law 159's reset), C (living control), D (a real lethal ATTACK through AuthoritativeApplyPipeline.refine then ApplyPath.apply_generation) and DC (non-lethal control). Per row: EMITTED, RESOLVED, APPLIED, holders before and after, totals, and the file:line of every ResourceTransferIntent.

No test files were added: the repro scripts stay out of main (scratch under /mnt/data2/rpg-measure/). Doc and ticket-level checks only: the registry no-drift check, frontmatter validation, done_checker_static. The host runs were the two repro scripts, one process each, gate rc 0, 3G cap.
