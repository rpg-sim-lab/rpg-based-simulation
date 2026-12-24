---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-M1-R3C-ADVENTURING-AND-JOB-CHOICE-READ-THE-OCCUPATION-NOT-A-ROLE-NUMBER
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-M1-R3C-ADVENTURING-AND-JOB-CHOICE-READ-THE-OCCUPATION-NOT-A-ROLE-NUMBER

## Title
R3c: quest scoring, job change and coming of age read the declared occupation, not a role number (item 6 stage R3c)

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 14; src 1-150; layers 3

## Request Summary
The part of item 6 stage R3 that must land before cognition code starts (owner #1093 8024823309: cognition waits for "the needed item 6 R3 rows"). Split off TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES by rpg-planner. These rows sit in goal scoring, adventure scoring and strategy, which the cognition slices rewrite.

Rows come from the item 6 inventory (branch rpg-m1-item6-name-branch-inventory, investigation.md, tree 3699fa408), accepted by rpg-designer. Sites below were re-read on main 99249d9f9 (inspected, nothing run).

## Scope
"Adventuring occupation" means a content role whose `role_family` is `adventurer` (item 8 spec point 2: `hero` and `hunter` today). It is read as that declared property, never as an id.

1. **R3-08** `src/domains/adventure/scoring.py:214`: quest capability matching is for a body whose occupation is an adventuring one, not for `EntityRole.HERO`.
2. **R3-10** `src/domains/adventure/scoring.py:435-438`: the x1.10 quest score, same condition.
3. **R3-11** `src/domains/adventure/scoring.py:189-194`: the HERO +3.0 on COMMISSION_QUEST is dead, because the only caller passes `faction_directives=None` (`adventure_scorer.py:170`). Delete the branch, and the parameter if nothing else reads it. Cognition C3 decides how directives reach a body.
4. **R3-12** `src/ai/goals/adventure_scorer.py:64-67`: the fallback to the role definition "hero" goes. A body with no `role_id` property resolves its profile from its own occupation's role definition only when that occupation is an adventuring one (rpg-planner, 2026-12-24: the unlimited rule would give routing to every classic-compiled guard, worker and merchant).
5. **R3-13** `src/systems/world_systems/routine.py:115-117`: the +15 on HARVESTING reads occupation `worker` through a declared value on the role, not `EntityRole.WORKER`.
6. **R3-17, R3-20** `src/ai/goals/occupation_change_scorer.py:14-20,33`, `src/systems/strategic_systems/intelligence.py:1200`: who may change job, and the destinations, come from the occupation and the role catalogue (`open_job`).
7. **R3-18, R3-19** `src/ai/coming_of_age.py:27-37,65,82`, `src/systems/lifecycle_systems/lifecycle.py:305`: the same for coming of age. The parent and headcount compares read the occupation.
8. **R3-21** `src/world/occupation_config.py:7-11`: density per occupation is a value in the role catalogue, as are the attribute and personality field each job reads. The two hand-synced candidate tables become one read of that data.
9. Remove the name-branch probe rows for these sites. `tests/architecture/**` belongs to testing-planner: send it the row list.
10. Update Bible ch04 for the changed readers (item 8 spec section 8 lists the lines).

## Out of Scope
- Known gaps after milestone 1, listed in the milestone 1 record ticket: R3-16, R3-25, U-05, U-06, U-07, U-08, U-11, and `EntityRole.HERO` itself.
- R3-03 (level-up gains): TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE, before cognition C1.
- R3-22, R3-23: allowlist rows with their reason, unchanged.
- A body taking up or leaving adventuring (item 8 stage 8c).
- Any new balance value: moved numbers keep their value.

## Acceptance Criteria
1. No site in Scope reads `EntityRole` or matches a role id, except one allowlisted read of the citizen role for a body with no occupation (rpg-planner, 2026-12-24).
2. Density, attribute, personality field and the harvesting value live in `data/content/social/roles.yaml` with load-time validation, at today's values.
3. One scenario through the real kernel, with default flags and a control: a body with an adventuring occupation and no `role_id` gets adventure routing, and the same body with another occupation does not. A second case shows a job change ending in a declared open job. The quest match and the x1.10 are unit-tested only: no live caller passes a quest registry or a group (changed 2026-12-24).
4. CI green; one independent review (#1093 8024911069).
5. The probe allowlist rows for these sites are gone.

## Related Tickets
- Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- Siblings: TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF (R3a), TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED (R3b)
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION (the writer these reads depend on)
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (merges first; shares `intelligence.py`)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (R3)
- docs/plans/systemic_world/m1_kernel_spec_item_8.md (points 2 and 4, sections 6 and 8)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
Item 6 inventory (see Request Summary).

## Related Code Areas
src/domains/adventure/, src/ai/goals/adventure_scorer.py, src/ai/goals/occupation_change_scorer.py, src/ai/coming_of_age.py, src/systems/world_systems/routine.py, src/systems/lifecycle_systems/lifecycle.py, src/systems/strategic_systems/intelligence.py, src/world/occupation_config.py, src/content/open_job.py, data/content/social/roles.yaml

## Assumptions / Open Questions
- Settle in the plan, by reading: which bodies have an empty occupation, or one that is not a role id (creature labels such as goblin_warrior). A body with no matching role definition gets no adventuring bonus and may not change job. A newborn has no occupation, so coming of age must still accept it.
- Roles `mage` and `shaman` declare legacy role HERO but may not be `role_family: adventurer`. If so, they lose the quest match and the x1.10. This follows the item 8 rule; state it in the PR body.
- Who may change job today is `EntityRole.CITIZEN`. The plan proposes the declared property that replaces it. New role fields need the plan-stage design review before code.

## Durable state, lifecycle and clocks
No new durable state. Reads move to `occupation`, which is already stored and checkpointed.

## Problem
Quest scoring, job change and coming of age still ask for a role number, so a body that changes work is judged by its old role. The cognition slices would be built on those reads.

## Approach
Read the occupation's role definition from the catalogue, and move the per-role tables into that data.

## Revert Path
Revert the PR; no state or save change.

## Implementation Notes
- Plan v2 with rpg-designer's answers: the profile's role_id tier and the HERO fallback are gone; a body is routed by a written cognition profile, or by its adventuring occupation's default profile.
- Only the citizen role declares that it may take an open job. A healer or a priest could before (same role number) and may not now.
- A population with no archetype now writes its role as the body's occupation through the spawner path, as the classic compiler does.
- The one role read for a body with no occupation is in the AI job-eligibility module, so the name-switch probe sees it.

## Test Summary
- One real-kernel scenario with a control, two kinds: a human and an orc body are routed with an adventuring occupation (hero, hunter) and not with another (guard, raider). The result checked is that the adventure scorer routes the body.
- A newborn with no occupation takes an open job through the kernel; load checks, job eligibility, head count, harvesting boost, career-change completion and assembled archetype-less bodies are unit-tested.
- Local: the routing scenario, the tests of the changed modules named above and tests/architecture pass. The host test kit was withdrawn by rpg-planner; CI is the full run.

## Files Changed
Content schema, validator and roles data; new occupation-role and job-eligibility modules; adventure scorer, scoring and service; job-change scorer, coming of age, lifecycle, strategy completion, routine; resolver; Bible ch04; tests; probe allowlist.

## Completion Summary
Quest scoring, adventure routing, job change, coming of age and the harvesting boost read the declared occupation; the job values are data on the roles. Accepted behaviour changes: classic-compiled mage and shaman bodies lose adventure routing; assembled archetype-less bodies gain an occupation; healers and priests may not take an open job; certification fixtures with an occupation that is no role id lose the hero profile fallback. Parity rows naming the deleted directive boost are stale until the milestone.
