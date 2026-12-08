---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT

## Title
Guild quests are stored with a kind no goal can match, and never become the current project

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
A2 (TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE) found that "ambition" takes 0.6% of held-project time, and that quest pursuit is 0. Evidence, #1045 7481096183 and probe 4 (`/mnt/data2/rpg-measure/three-view-kit/a2_quest4/probe4.out`, S9 7481131344, executed on the FLW s42 5000-tick equality base):
- 17 quest projects were created, all at guild visits. 0 ever became current. None completed. 7 ended ABANDONED at their owner's death; 10 were still ACTIVE at the end of the run.
- Each one holds a live-project slot (max_active_projects = 3, strategic.py:612). Bodies 36, 21, 11, 4, 47, 49 and 61 each hold two stuck quests.

Code read on origin/main (inspected by rpg-implementer-2; generator.py and same_kind rechecked by rpg-planner):
- src/quests/generator.py:190-192 builds QuestState(kind="quest"), a plain str. src/systems/world_systems/quests.py:152 does the same.
- src/ai/goals/live_record_route.py:86 continues or makes current an existing record only for a goal of the same kind. same_kind (src/core/strategic.py:486-492) needs the same enum class.
- No GoalKind "quest" exists. The adventure route's candidate is ProjectKind.QUEST, which is never class-equal to a str "quest" record.
- Nothing coerces the str: there is no validator on ProjectState or QuestState, patches.py:573 stores the object as given, and the checkpoint uses pickle.
- intelligence.py:1053 resumes only SUSPENDED projects, and a guild quest is never suspended.

Investigation (2026-12-08, inspected) corrected the original assumption: typing the kind cannot make a quest current. The lookup in `route_live_record` is given a `GoalKind` candidate, so no goal matches a `ProjectKind.QUEST` record, and a guild quest has no objective to walk to. The owner split the work (#1045 7505422615, "Defects now, pursuit later").

## Scope
- Type the quest kind (`ProjectKind.QUEST`) in all three builders: `src/quests/generator.py`, `src/certification/scenarios.py`, and `QuestGenerationSystem.quest_to_project` (`src/systems/world_systems/quests.py`). The last has no caller in `src/` (tests call it); it is typed because it is the same defect (lead, 2026-12-08).
- A quest that reaches REWARDED ends its project record `COMPLETED` through the authoritative apply path, so it frees its live-project slot. No tuning value.
- Bible 04, a divergence entry and the parity ledger.

## Out of Scope
- Pursuing a held quest (goal, objective, utility, a quest that cannot be pursued): TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD, post-M1 cognition milestone.
- The other kind strings outside `ProjectKind`, and party-sync objective kinds.
- Migration of saved checkpoints that hold the str kind.
- A gate-world before/after run: nothing on those worlds is rewarded in the measured run, and no behaviour reads a quest that is not current.

## Acceptance Criteria
- A quest built by any of the three builders has `kind` of type `ProjectKind`, value `QUEST`.
- A REWARDED quest's record is `COMPLETED`, no longer counts against `max_active_projects`, and is cleared as current if it was current. An unpaid quest stays live; an `ABANDONED` record is not changed.

## Related Tickets
TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE; cognition part A epic (owner 7471392508); TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/mechanics/07_social_political_dynamics.md §7; docs/parity_ledger/strategic_cognition.yaml

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT/ (plan, investigation, test plan, written at close); /mnt/data2/rpg-measure/three-view-kit/a2_quest4/probe4.out; #1045 7481096183, 7481131344

## Related Code Areas
src/quests/generator.py; src/quests/service.py; src/engine/patches.py (QuestPatch); src/certification/scenarios.py; src/systems/world_systems/quests.py; src/ai/goals/live_record_route.py (read only)

## Assumptions / Open Questions
- Answered at investigation: world-authored `ProjectKind.QUEST` quests are never matched by a goal either.
- Owner: fix now (#1045 7483618747), then "Defects now, pursuit later" (#1045 7505422615).

## Durable state, lifecycle and clocks
`QuestState` records in strategic state. `quest_status` REWARDED now moves `ProjectState.status` to COMPLETED; death still ends a live record ABANDONED. No clock added.

## Problem
A guild quest's record carries a str kind, and a finished, rewarded quest stays ACTIVE and holds one of the live-project slots for the body's life. Where: src/quests/generator.py:193 (the kind) and src/engine/patches.py:631 (QuestPatch.apply, which moved only `quest_status`).

## Approach
Type the kind in the builders; close the record in the quest apply path when the quest is rewarded.

## Revert Path
Revert the commit: the str kind returns and rewarded quests keep their slot again.

## Implementation Notes
On Python 3.13 an f-string of a typed kind prints `ProjectKind.QUEST`: the replay fingerprint text and the cognition graph label of a quest record change, as for every other `ProjectKind` record. Canonical state and replay chunks store `quest` as before.

## Test Summary
All runs deselect `slow` and `extra_slow`.
- Dev check on f6d9be9f9 (S9 #1045 7510347234): new test file 12 passed; tests/unit/quest 93; tests/unit/engine 1864 passed, 3 skipped; tests/unit/systems 18; tests/unit/certification 8; tests/certification 78 passed, 1 skipped; naming files outside those dirs 564 passed, 1 skipped, 1 xfailed; tests/architecture 267; fixture and golden set 1102 passed, 67 skipped, 1 failed; import contracts 17 kept. It did not pass: code health had one blocking new row from this change (QuestPatch.apply, cognitive complexity 18), and the mypy step printed nothing, so it counted as a fail.
- Re-check on a8f9dc68a (S9 #1045 7513189676): new test file 12; tests/unit/quest 93; tests/unit/engine 1864 passed, 3 skipped; naming files outside those dirs 449; tests/architecture 267; mypy gate 0 new errors; code health OK (3 new and 2 worse rows, all report-only duplicate blocks in files this change does not touch); import contracts 17 kept.
- Known red, not caused by this change: tests/codebase/test_codebase_health_snapshot.py::test_make_target_runs_successfully_end_to_end. The make target uses the repo `.venv`, which has no ruff (platform: that venv is behind the lock).
- integration_certification is all slow-marked: not covered locally or by PR CI. The scheduled slow run after merge covers it (detection, per the adopted routes). Files: tests/integration/certification/test_catalog_arena_smoke.py and tests/integration/certification/test_catalog_vs_legacy_scenario_semantics.py. They exercise certification/scenarios.py, which this change touches.
- tests/regression/test_behavioral_5k.py not run (extra_slow, slow schedule). No gate-world run: no movement expected.

## Files Changed
- src/quests/generator.py, src/certification/scenarios.py, src/systems/world_systems/quests.py: the quest kind is `ProjectKind.QUEST`.
- src/quests/service.py: `close_rewarded` and `updated_record`. src/engine/patches.py: QuestPatch.apply calls them and clears a closed current record.
- tests/unit/quest/test_guild_quest_record.py (new).
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md §2.264, docs/parity_ledger/strategic_cognition.yaml (STRAT-364), docs/simulation/quest_contract.md.

## Completion Summary
Done as the two defects only. All three quest builders write `ProjectKind.QUEST`, and a rewarded quest's project record ends `COMPLETED` and frees its slot. Held quests are still never made current and no body pursues them: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD. `quest_to_project` has no caller in `src/`.

Deviation from the plan: the code-health fix was approved as a helper on QuestPatch and went to `QuestService.updated_record` instead, because a helper in patches.py needed two more function-local imports against that file's PLC0415 ceiling. rpg-planner accepted it.
