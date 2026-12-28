---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# Investigation: a held quest takes no place among the goals

Read at commit a702cf33b (main plus quests PR 2). Files read only; nothing was run. "Inferred" marks what was not read directly. Short names: `core` = `src/core/strategic.py`, `intel` = `src/systems/strategic_systems/intelligence.py`.

## The ticket's premise is not true today
- The ticket says a body has 1 + mind // 5 places, cut by hunger and sleep debt. That formula is `CapacityService.derive_profile` (`src/strategy/cognition_capacity.py:15`). Its only caller is `derive_cognition_profile` (`intel:1488-1492`), which nothing in `src` calls.
- `V2EntityBuilder.cognition` is the only setter of the profile, and no `src` file calls it. So every built body keeps the default (`core:809-824`): **3 places**, 8 leads, 5 concerns, whatever its mind or hunger.
- This is already filed: `TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER` (open, P1). `registries/mechanisms.yaml` says the same. It is static evidence; its Part 1 count has not been run.
- The fix is still right. At 3 places, a quest plus two other live projects fills the body. With one or two places, after that ticket's Part 2, it becomes necessary.

## Who counts places
| Site | Count today |
|---|---|
| `intel:1282-1283` goal admission | `has_project_capacity`: every live project |
| `src/ai/goals/scorers.py:414` guild visit bid | the same |
| `src/town/quest_offer.py:61` `quest_budget`, the hall | the same, then `quest_hold_max` (1, `guild_settings.yaml:14`) |
| `src/systems/strategic_systems/detour.py:162-261` trim | `live_projects_in_the_trim`: live, less one hunger and one sleep project |
| `src/engine/pipeline_phases/capacity_enforcement.py:83-94` trim | the same; drops the lowest score first |

- A quest's own bid never needs a place: `needs_a_new_place` is false when a live record of the kind exists (`src/ai/goals/live_record_route.py:201`). Quests are left out of nothing themselves; they push other goals into `left_out`.
- `runs_own_clock` (`core:516`) is False; `QuestState` returns True while ACTIVE or REWARD_PENDING (`src/core/models/quests.py:56`). `expire_suspended` already skips such a record (`core:629`).
- A trim removes the record with no end (`src/engine/patches.py:577`).

## Other writers of `strategic.projects`
- The strategic pass adds and ends records; `expire_suspended` ends old suspended ones; `QuestRewardPhase` (`src/engine/pipeline_phases/quests.py:87-111`) ends a quest at its deadline; the hall adds one. None of them reads the count this ticket changes, except as listed above.
- The detour trim reads the body as it was before this pass's choice, and does not clear `current_project_id`. So it can remove the project just resumed (inferred; exists today). The one exempt quest can no longer be hit.

## Two held quests
The hall gives a second only if `quest_hold_max` is raised, or a scene stages it. One is outside the count (the current one, else the newest). The other counts as any project: it takes a place and can be trimmed without an end.

## The ticket's control mixes two changes
"The same record as a plain project" also has no pursuit: `QuestGoalScorer` (`src/ai/goals/quest_scorer.py:34-58`) bids only for a `QuestState`. The plan keeps the identical record in both arms and switches the exemption off in the control.
