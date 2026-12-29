---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
artifact_type: plan
date: 2026-12-29
tags: [testing, observability]
---

# Plan

One rule decides everything: a quest is counted once per body and project id, and a number that could not be read is never 0.

1. **First check** (no code): how the replay writes the quest update (`entity_updates[<id>].quest`: `quest_id`, `status_set` as a name or a number), and how a project record writes `kind`. Read the serializer and the update model; the real-kernel test proves it. Updates of two quests of one body in one tick arrive as one update with `quest_id` "MULTI" and the real ones in `multi_updates`: read those, and never count "MULTI" as a quest. If the replay does not hold the status at all, "finished" becomes "not measured" with that reason; go on with the other two.
2. **New file `tools/test_architecture/nightly_batch_quests.py`.**
   - `quests(run_artifacts) -> {"created": n, "taken": n, "finished": n}` or `{"not_read": "<reason>"}`, with the same exceptions caught as `nightly_batch_repeat.repeated_moves`.
   - Call `nightly_batch_repeat.check_manifest`, then refuse a replay with a missing tick, as `walk` does.
   - created and taken: from `cognition_metrics.collect` and `project_use`, the entry of the quest kind. No second reader for them. No entry means 0 and 0.
   - finished: one own pass over `iter_updates`: a (body id, quest id) whose quest update sets COMPLETED, REWARD_PENDING or REWARDED, or whose project record in `projects_add_or_update` carries one of them, kept in a set, so each quest counts once. A retry of an unpaid quest sends the same status again and must not count twice.
   - Quests a body holds before tick 1 are not in a replay as new. Do not add them to "created". If one is taken or finished during the run and shows up in the replay, `project_use` counts it there; leave it. Say this in the module's docstring in one sentence.
   - Bodies added during the run with quests already held (`entities_add`): only write down in the ticket whether that happens in the real run; do not build for it.
3. **`nightly_batch_metrics.compute`**: `cell["quests"] = nightly_batch_quests.quests(run_artifacts)`, beside `repeated_moves`.
4. **`nightly_batch_checks`**: three columns `quests created`, `quests taken`, `quests finished` at the end of the existing table (one row per world and seed is there already). A cell without the block, or with `not_read`, shows `NOT_READ`, and `_unread_lines` names the reason. No alarm and no limit.
5. **Runbook** `docs/testing/nightly_batch_runbook.md`: one short paragraph with the three counts and what each one is.

## Changed during the build
- Step 2, created and taken: not "the entry of the quest kind". An adventure route gives a body a plain project of kind QUEST (`domains/adventure/mapper.py`: go and accept a quest), which is not a quest record. The module keeps, in each body `collect` returns, only the project ids whose replay record carries `quest_status`, then sums `project_use`. Still no second reader of created and ever-current.
- A quest status in a form other than a `QuestStatus` name makes the block `not_read`, so it can never read as 0.
- `tests/unit/tools/test_nightly_batch_{checks,compare,runs}.py`: their built cells got the `quests` block, else they read "not read".

## Scope guards
- Nothing in src/, data/, config/, `rpg_gate_run.py`, `rpg_gate_harness.py`, `kernel_pinning.py` or `cognition_metrics.py`.
- No section and no row in the daily report (issue 1355).
- An older batch without the block must still be readable as the reference side.

## Acceptance map
Criteria 1 and 2: steps 2 and 4. 3 and 4: the real-kernel test. 5: testing-planner measures it. 6: after the merge. 7: step 5.
