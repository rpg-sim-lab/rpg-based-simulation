---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT

## Title
Guild quests are stored with a kind no goal can match, and never become the current project

## Status
OPEN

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

## Scope
Owner ruling, #1045 7483618747: "Fix now as a defect". Keep it small.
- Make a guild-issued quest selectable as the current project through the authoritative path. Give it a typed kind (ProjectKind.QUEST or an equivalent typed record) at construction, in both builders (generator.py:190-192, quests.py:152), so same_kind matches.
- Lifecycle rule, CONDITIONAL (lead 2026-12-07). It is a new rule, not a repair. First measure the kind fix alone. If quests then become current and complete, so their slots free themselves, drop the rule and file it as a follow-up. Otherwise:
  - add only the smallest rule that frees a slot held by a quest that can never be pursued;
  - the plan carries rpg-designer's ruling on when a quest is abandoned or expires, and why;
  - the S10 states the rule as its own line, with its own before/after;
  - it must fit docs/mechanics/04_strategic_cognition.md:263-271 and 07 §7;
  - any timer value goes in a data file.
- Mechanics Bible and parity ledger updates in the same change.
- Tests: a guild quest becomes current and progresses, and a str kind is typed or rejected at construction.
- Before/after measure. Use A2's cognition_metrics, plus a probe-4-style count, on the same pinned world, seed and ticks, base vs fix:
  (1) quests that ever become current;
  (2) live-slot use: slots held by quests, and per-body counts of stuck quests;
  (3) A2's class table (survival / conflict / work / ambition / roaming shares).
  Each run needs a lead S9 first.
- Test scope: this changes behaviour, so it runs the full affected test trees (tests/unit, integration, mechanic_scenarios, tools, plus tests/cli, tests/api and import_contracts ci), every test that names a changed module, mypy and the code-health gate before the S10.

## Out of Scope
- The other kind strings outside ProjectKind (combat_engage, resolve_blocker, …): A2 reports them as a separate finding.
- Party-sync objective kinds: TCK-20261207-A-PARTY-FOLLOWER-HOLDS-ITS-LEADERS-OBJECTIVE-FOR-ALMOST-THE-WHOLE-RUN.
- Balance of how often quests are taken.

## Acceptance Criteria
- On a gate-world run, quest projects become current. A2's cognition_metrics shows non-zero quest time, and the ambition share is reported before and after.
- No live slot is held by a quest that can never be pursued.
- Determinism holds.
- The tests, Bible and parity entries named above are in place.

## Related Tickets
TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE; cognition part A epic (owner 7471392508)

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/mechanics/07_social_political_dynamics.md §7; docs/parity_ledger/strategic_cognition.yaml

## Related Stored Artifacts
/mnt/data2/rpg-measure/three-view-kit/a2_quest4/probe4.out; #1045 7481096183, 7481131344

## Related Code Areas
src/quests/generator.py; src/town/guild.py; src/engine/pipeline_phases/guild_visit.py; src/systems/world_systems/quests.py; src/ai/goals/live_record_route.py; src/core/strategic.py; src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Does the adventure route's QUEST candidate also never match world-authored ProjectKind.QUEST quests? Check at investigation.
- Owner ruled fix now (7483618747), so it no longer waits for B1-B7.
- Order: lane B (rpg-implementer-2) after A2's PR lands, because the fix moves the A2 baseline numbers. It goes before the A1 relabel hotfix. The A2 gate-world baseline is the "before" of the measure.
- Which goal or route continues the quest, and how a body moves toward its target: the plan proposes this and rpg-planner rules on it. If the answer is a design question, it goes to rpg-designer via the lead.

## Durable state, lifecycle and clocks
ProjectState / QuestState in strategic state, a durable typed record. The lifecycle needs defining: created, current, progressed, completed, expired or abandoned.

## Problem
Guild quests are created but can never become the current project, so bodies never pursue them, and they take up project slots.

## Approach
Type the quest kind at construction so the same-kind continuation matches, and add the smallest lifecycle rule that frees a slot. Measure before and after with A2's tool.

## Revert Path
Revert the commit. Quests go back to being created but never pursued.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
