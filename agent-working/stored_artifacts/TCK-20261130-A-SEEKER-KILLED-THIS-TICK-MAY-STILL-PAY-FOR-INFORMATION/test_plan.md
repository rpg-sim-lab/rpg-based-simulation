---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION
artifact_type: test_plan
tags: [combat, lifecycle]
---

# Test plan: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION

Written at close (2026-11-30): this ticket was a repro-only investigation, so the artifact records what was done and found; it was not written before the work.

Method: Scripted tick: a seeker with 100 coin and an active INFORMATION_SEEKING project, a provider with 50 (reliability 0.5, price 20). Rows A (hand-made lethal update), C (living control), D (a real lethal ATTACK through the pipeline then ApplyPath.apply_generation) and DC. Per row: EMITTED, RESOLVED, APPLIED, coin by holder before and after, totals, and the file:line of every intent. A read of every reader of a dead body's leads, and of any revive path, was made without running.

No test files were added: the repro scripts stay out of main (scratch under /mnt/data2/rpg-measure/). Doc and ticket-level checks only: the registry no-drift check, frontmatter validation, done_checker_static. The host runs were the two repro scripts, one process each, gate rc 0, 3G cap.
