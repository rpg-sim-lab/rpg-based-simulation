---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
artifact_type: investigation
date: 2026-12-29
tags: [testing, observability]
---

# Investigation

Read on main 380d9b03a3 (inspected, nothing run).

- A quest is a `QuestState`, a kind of `ProjectState`, held in `entity.strategic.projects`. `quest_status` is ACTIVE, COMPLETED, REWARDED or REWARD_PENDING. Its project kind is `ProjectKind.QUEST`.
- The replay holds changes only. A body's new or changed projects are in `entity_updates[<id>].strategic.projects_add_or_update`; its current project is `current_project_id_set`. `cognition_metrics.collect` reads both, and `project_use` gives created and ever-current per kind.
- A quest finishes through its body's quest update, `entity_updates[<id>].quest` with `quest_id`, `progress_delta` and `status_set`, not through `projects_add_or_update`. In `src/engine/quests.py` a quest that reaches its goal gets `status_set` REWARD_PENDING in that tick; REWARDED follows on the apply path once it is paid and may be in no record. `collect` does not read the quest update, so "finished" needs its own pass.
- The world compiler also gives bodies quests at the start. Those are in the compiled state, and in no replay record until they change. A body added during the run arrives in `entities_add` with its projects.
- `quest_status_updates` at the top of a tick's update is about the world's quest registry (offers nobody holds). Not counted here.
- `quest_reward_dispensed` events are counted in every batch already (868, 891 and 870 in the three saved batches on 7b9e9965e). It is not checked whether one quest can pay more than once; the new count can be compared with it.
- `nightly_batch_repeat` shows the pattern to follow: `check_manifest`, a walk over `iter_updates`, a refusal when a tick is missing, `{"not_read": ...}` on an error.
