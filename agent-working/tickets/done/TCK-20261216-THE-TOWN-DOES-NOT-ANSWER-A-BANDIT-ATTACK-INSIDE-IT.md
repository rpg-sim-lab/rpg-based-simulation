---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT

## Title
The town does not answer a bandit attack inside it: there is no group defence, guards do not converge on the attacker, and heroes fight alone

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 8; src 50-200; layers 3

## Request Summary
Filed by rpg-planner on the owner's order for cell 3 (#1093 7753103306, option B, relayed by lead-planner-u24 on 2026-12-16). In urban_political s42 1000t after #1139 (held-pursuit wake), two bandit_company bodies (14 and 16) stop being frozen on ENTITY_MOVE and kill 16 of the 20 dead, both hero_guild heroes included. The town falls from 25 to 10 alive out of 30 (q58 trace, PR #1140, `stored_artifacts/TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE/investigation.md`, "Cell 3 follow-up"). Bandit 16 is a level-2 GUARD of bandit_company. It kills its victims one at a time: 2 shopkeepers, 4 town guards, 4 workers and both heroes. The town's guards do not converge on it, nobody forms a group against it, and each hero meets it alone. The hostility is data-driven (`faction_relationships.yaml`, `bandits_to_town` and `bandits_to_merchants`) and the bandits act as designed. What is missing is the town's answer. This is a design/balance question first and code second.

## Scope
1. Design read (rpg-designer), before any code: what the town is expected to do when a known hostile kills inside it. Who answers (guards of the attacked faction, allied factions, heroes), how far the alarm travels, and how a group forms and ends. Use existing mechanisms first: party coordination and group shared target (ch07; §2.149 "a hostile that hit you outranks the group's shared target"), the faction directives (GUARD + DEFEND_BORDER), and the PATROLLING project that GUARD's routine boost reads but nothing creates (named in TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET).
2. Measure first on the post-#1139 main head, urban s42 1000t plus the anchor sample: per hostile kill, how many same-faction or allied combatants were within alarm range, how many moved toward the attacker, and the size of the fight (1v1 or group).
3. Implement the ruled response as one general rule: a threat witnessed or reported in a faction's own area raises a defend response for that faction's combat-able members and allies. No kind-, role- or case-keyed exception (kinds are equal, only properties differ: #715 7074277591; no narrow exceptions to world rules: #1093 7651419538; no case-specific quick fixes: #1045 7505730069). No fixed timers. The ranges and thresholds go in a data settings file.
4. Unit and scenario tests: guards within range converge on an attacker inside the town; a hero joins as part of a group, not alone; the response ends when the threat dies or leaves.
5. Docs: ch04 / ch07 (defence and group response), the parity rows involved, and a divergence line if behaviour changes.
6. Re-measure the anchor sample before readiness (behaviour PRs move pillars). Report the urban s42 1000t population at 1000t against the 10-of-30 baseline.

## Out of Scope
- Changing faction hostility data, or the number of initial bandits (owner: not more bandits, as recorded in TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET).
- Road traffic robbery and road defence (TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET). This ticket covers threats inside the town. If the design read finds one mechanism serves both, merge them there and say so in both tickets.
- Town conflict as a political track.
- Cognition rework (cognition milestone).

## Acceptance Criteria
- [x] A design ruling (rpg-designer, and the owner if it is a gameplay-direction change) is recorded in this ticket before code.
- Moved, not met by step A (to TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK): When a hostile kills inside a town, combat-able members of the attacked faction and its allies within the ruled range move to engage, shown in the executed measurement as more combatants per hostile engagement than the post-#1139 baseline.
- Moved, not met by step A (to TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK): Heroes in town meet a town-killing hostile as part of a group, in the scenario test and in the measured runs.
- [x] The rule has no kind, role or case keys, and its settings live in a data file.
- Moved, not met by step A (to TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK): The ONE re-anchor's cell 3 (urban s42 1000t ECONOMY) is re-anchored after this lands, with a label citing this ticket.

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK (step B and the unmet criteria, split out at close; owner #1093 8025134361)
- TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE (PR #1140; the cell 3 trace)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (cell 3 stays HELD until this ticket lands)
- TCK-20261214-A-HELD-PURSUIT-IS-NEVER-RE-DECIDED-BY-THE-BRAIN (PR #1139, the change that freed the bandits)
- TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET (road defence, PATROLLING)
- TCK-20261101-A-HOSTILE-ATTACKING-YOU-OUTRANKS-THE-GROUP-SHARED-TARGET (§2.149)
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG (a defend response of another kind)
- TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER (needed to measure who engaged whom)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md (party coordination)
- docs/guidelines/intentional_divergences.md §2.149
- docs/engine/known_limitations.md §1.6

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT/design_read.md (rpg-designer's design read v2, sha256 b8170c8188e2458a of the body; cite fix only over v1 f15d192befe6da93; owner answers recorded)
- agent-working/stored_artifacts/TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE/investigation.md (Cell 3 follow-up; on main once #1140 merges)

## Related Code Areas
- src/engine/hostility.py (ATTACK_RELATIONS)
- data/content/social/faction_relationships.yaml
- faction directive propagation (GUARD, DEFEND_BORDER) and group shared target selection

## Assumptions / Open Questions
- Owner chose B for cell 3 (#1093 7753103306): hold the cell, and file this ticket rather than accept the overrun as the baseline.
- Open for the design read: is the expected answer "the town wins", or only "the town fights back as a group"? The acceptance criteria assume the second. The outcome is measured, not pinned.
- DESIGN READ v1 (rpg-designer, 2026-12-16; main-checkout `.claude/handover/drafts/rpg-designer-town-defence-design-read.md`, sha256 f15d192befe6da93, 126 lines; inspected from code, nothing run). Summary:
  - Cause (to be confirmed by the step-2 measurement): CombatEngageScorer proposes a fight only against a hostile the body itself sees within 10 tiles. A witness only updates its estimates. CALL_HELP is a no-op, and GUARD_ALLY and RESCUE_ALLY are never selected. Groups form only from contracts. DEFEND_BORDER and PATROLLING are dead and are not revived here.
  - Step A: a typed ThreatReport (attacker, victim, place, tick, SEEN within 10 or HEARD within 20 via the victim's cry; `cries_out` on the body model). At most 4 per body. A report ends when the attacker is seen dead, when the place is reached and found empty, or after 300 ticks. No relaying in v1.
  - Step A: CombatEngage widened to report attackers. Its score is today's base x defend_weight (archetype data) x closeness x relation to the victim x can-win. Low defend_weight bodies flee through the existing flee proposal. Target order gains "attacking an ally I hold a report on" after self-defence.
  - Step B (its own step, measured apart): can_overcome counts side power by the same rule as for the other side: `company_min_bodies` (2) or more companions within `company_radius_tiles` (4) raise the own band by one, for every kind (owner #1093 7990181556; replaces radius 5 and weights 1, 0.5, 0.25). Who counts as a companion, the defender's weighing and the required tests: rpg-designer's note of 2026-12-23 (sha256 f4d41acd), sections 2 and 3.
  - Step C (only if measured answerers arrive and die one at a time): a DEFENCE group contract.
  - Pre-registered pass: median allied combatants on the same attacker within 100 ticks of its first hit is 2 or more; at least 50% of hero engagements have an ally on the same attacker; every report ends by a named cause. Deaths and the alive count are reported, not gated.
  - Before code: a paper chain of hits needed to kill for a level-2 bandit against 1, 2 and 3 level-1 guards (owner rule 7651596373).
  - Owner questions (answered below), sent via the lead: (1) the target is "fights back as a group"; (2) side strength in can_overcome for every kind, which lets packs hunt people; (3) the settings table in section 4 of the read.
  - Flag: there is no hero_guild<->bandit_company relationship row. Hostility data stays out of scope; the ally relation covers heroes.
  - rpg-planner note: defend_weight is per-archetype data, not a code branch. It still sorts bodies by archetype, so it is put to the owner in question 3 (rules #715 7074277591 and #1093 7651419538; my first draft cited 7506452892 for this, which is in fact the delivery-routes answers; the no-case-specific-fixes direction is #1045 7505730069).
- OWNER ANSWERS (#1093 7753579941, 2026-12-16, relayed by lead-planner-u24):
  1. Target: the town fights back as a group, not "the town wins". The pre-registered pass in the design read stands.
  2. Step B (side strength in can_overcome) applies to every kind, as its own measured step after step A.
  3. All settings in section 4 of the design read are accepted. defend_weight is per-archetype data.
  - TIMING: after M1. No pickup now (#1093 7609112756, no todo pickups until M1 closes). Cell 3 of the ONE re-anchor stays HELD until this ticket lands.
- The measurement needs the attacker on engagement events. Until the target_id ticket lands, use the defender snapshots and the tactical ATTACK records, as q58 did.
- KNOWN LIMIT (rpg-planner 2026-12-23; also goes in the PR body): a guard answering an attack can be pulled off it by a `resolve_blocker` project on a `block_no_partner_*` entry, which then displaces `combat_engage` (read from the q343 trace, head 6051ebc42). Held as TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK; it does not block step A.
- KNOWN LIMIT (rpg-planner 2026-12-23, after rpg-designer's read; this sentence also goes in the PR body): Guards come, but do not strike an attacker they judge stronger: they leave by the safety retreat, and while beside it their watch posture withholds the attack. Evidence: q348 region scene, full_s42 and full_s43 only; the other valid runs hold no attack on the town. Cause: every body there has safety_pressure 0.9 from its need and drive profiles, above the 0.75 line (`tactical_threat.py:44`), so a present threat term makes it retreat (`tactical_threat.py:125`); a guard is outmatched at 1.5 of 1.5 and no check counts its own companions. No claim that the town defends itself. The cause goes to rpg-designer for step B.
- Observed, not a step A defect (q348, read in source): a guard also holds a report about an ENEMY that was hit (the shopkeeper's free swing on the retreating brute at tick 1). It gets no answer: the relation factor for a hostile victim is 0 (`danger_reports.py:231`, `data/content/perception/danger_settings.yaml:22`). It only makes the holder re-decide early (`work_queue.py:70`, `intelligence.py:279`) and uses one of the four report slots.

### Town wipe-outs: evidence (rpg-planner, 2026-12-22; added 2026-12-24 as written, not re-checked)

Source: nightly batch run 51071236167 (head d655b09b9, src and data equal to 55c9314ce), 3 worlds x s42-49, 7,200 ticks; read with rpg-measure/testing-branch-scope/human_faction_split.v1.py. Executed.
- frontier_living_world and urban_political: 6 of 16 seeds end with 0 non-bandit humans (FLW 42, 46, 49; urban 42, 45, 49). crowded_frontier: 0 of 8 (its low is s48, 2 of 20 left).
- In those 16 seeds: a starting bandit alive after day 1 -> 0 left (6 of 6); none alive -> 4 or more left (10 of 10). Association only.
- Second batch (testing-branch-scope/nightly-batch-repeat, same head, same seeds): final hash equal in 24 of 24 cells. It confirms the runs repeat; it is not new evidence for the association.
PREDICTION, written before any new seed is read: in new FLW/urban seeds at 7,200 ticks with the same src, "a starting bandit alive after day 1" matches "0 non-bandit humans left" in every seed. One mismatch breaks the "exact" claim. Test it on the 16-seed baseline batch.

#### Before/after #1203, seeds 42-49, 7,200 ticks (testing-planner's report 12-22; not re-checked by rpg-planner)
Before = run 51091756319 (64c0686a1); after = 51071236167 (d655b09b9). Table: testing-branch-scope/before_after_1203.s42-49.txt.
- Seeds with 0 non-bandit humans: FLW 0 -> 3, urban 1 -> 3, crowded 1 -> 0. FLW + urban 1 -> 6 of 16 (p 0.04, measure picked after seeing the data); all three 2 -> 6 of 24 (p 0.12). Not proof.
- The bandit link does NOT hold before #1203: FLW s42, 44, 49 had a bandit alive after day 1 and 13, 2, 14 others left.
- WOLVES, FLW, 8 seeds: killed by others 1 -> 32+ (goblins 14, bandits 12, spiders 4, town 2); humans killed by wolves 0 -> 7; small plant eaters killed by wolves 19 -> 11.
OPEN (mine): was the wolf change meant? Known so far: kernel spec item 2 point 4 means a wolf to judge a WOUNDED person beatable, so some wolf-on-person kills were intended. The 32 wolf deaths are not explained. Read #1203's PR body (what was disclosed) and the wolf fights: who struck first, basis and bands of both sides.
Fixed measure for the 16-against-16: seeds with 0 non-bandit humans, FLW + urban together, new seeds 50-57 counted on their own first.

#### Seeds 50-57 read 12-22 (session 23, executed; human_faction_split.v1.py, wolf_deaths.v1.py, wolf_fights.v1.py in testing-branch-scope)
- Fixed measure (FLW + urban, 0 non-bandit humans): before 1 of 16, after 1 of 16. All 32: 2 -> 7 (Fisher p 0.15). The rise did NOT repeat. crowded: new 0 -> 3 of 8, old 1 -> 0.
- PREDICTION BROKEN: starting bandit alive after day 1 in FLW 53, 54, urban 52, 53, 56; left 1, 0, 20, 21, 4.
- WOLVES (FLW) repeat: killed by others 1 -> 33 (old seeds), 1 -> 22 (new). The other side opened 44 of the 55 lost fights. Before #1203 wolves and humans never attacked each other; goblin-wolf openings fell (187 -> 90) but far more end in a death (2 -> 33 of these).
  Reading (not traced per fight): bodies that judge "I can win" now see the fight through. No defect shown. Under 7883066824 it is a survival shift: disclosed, no kit, no tuning.

## Durable state, lifecycle and clocks
Step A plan (rpg-implementer-2, 2026-12-22): typed DangerReport in MemoryModel, one writer phase, sim-tick clock, four named end causes; see staging_artifacts plan.md section 1. Plan only; no src until rpg-planner approves and #1203 merges.

Original note: to be set by the design read. Any alarm or defend state that lasts past one tick needs a typed model, an owner, an end condition and a clock.

## Problem
With its bandits free to act, the town ends 1000 ticks with 10 of 30 alive (20 dead, 16 of them killed by two bandits), one fight at a time, because nothing makes its defenders respond together.

## Approach
Step A: a damaging hit gives bodies that see or hear it a typed, bounded DangerReport; their own scoring adds a COMBAT_ENGAGE answer scaled by defend_weight, closeness, relation to the victim and can-win, and the ordinary project switch decides.
Left out: fleeing on a cry, guard duty, occlusion, passing reports on. Nothing is measured in a world yet.

## Revert Path
Revert the PR. The cell 3 re-anchor waits for this ticket, so a revert leaves it HELD.

## Implementation Notes
For the PR body (owner #1093 7949758094, 7950561442):
- One new faction-verdict row (`danger_reports.py` `_relation`): asks about the victim and the known attacker.
- Groups ignored for lack of a relationship row: town: forest wardens, arcane circle, dwarven mine clan, spirit court; hero guild: arcane circle, dwarven mine clan.
- A weight of 0.1 (workers, merchants, town healer) is too low to act on, so none of them come to help.

Step A code, 2026-12-22 (plan.md; deviations listed at its end). New: `src/engine/danger_reports.py` (writer, scoring reads, wake), `src/content/danger_settings.py`, `data/content/perception/danger_settings.yaml`, `src/domains/combat_engagement/real_combat.py` (moved from `phase.py`). The writer runs after combat engagement in the apply pipeline. Wake: the strategic pass weighs a new report on the next tick, and the scheduler wakes a working body only when the report has become its current project.

Open for rpg-planner: two values the plan does not give (`report_merge_radius_tiles` 3, `cannot_win_factor` 0.5), and one new faction-verdict site (`_relation`) that needs a row in `tests/architecture/faction_verdict_sites.yaml`; that test is expected red until then.

Layering moves, 2026-12-22 (test run q262 found a circular import and two broken import contracts). **Claim to check: same functions, same order**; the T1-T4 scenarios and the danger tests must pass with unchanged expectations, and the only edit in them is an import path.

- `WITNESSED_COMBAT_RADIUS` to `core/combat_constants.py`; `report_target_id`, `is_report_objective`, `has_new_report` to `core/danger_report_objective.py` (the last through `MemoryModel.has_danger_report_from`, so `dangers` keeps its two readers); `report_outcome` to `ai/goals/report_answer.py`; `perceived_hostiles` to `engine/perceived_neighbours.py`.
- `ai/goals/scorers_support.py` keeps the name as a re-export because `observability/run_ledger.py` may not import engine.
- Moved gate rows, none added or loosened: the radius row in `tuning_literal_allowlist.yaml` (`renamed_from`) and the `file` of the `perceived_hostiles` row in `faction_verdict_sites.yaml`.

Re-record, 2026-12-23 (rpg-planner approval): `tests/unit/kernel/golden/live_signals_v1.json` and `tests/fixtures/event_extractor_characterization/kernel_runs.jsonl`, no other fixture. Cause, read in q293 (`/mnt/data2/rpg-measure/town-defence/first_diff/out_run1/report.txt`): the golden moves only in the new phase's counters (`phase_runs` +1, `run_danger_reports` 1); the lifecycle scenario moves from tick 154, where bodies write reports of an attack on goblin 15, and report holders then take their next strategic turn early (the same goals the base takes later). `extract()` scans only updated bodies, so holders also show extra `belief_stale` and `progression_plateau_detected` events. The wake stays as planned (rpg-planner ruling): a hearer re-decides early even when it does not answer.

Scenario attacker, 2026-12-23 (rpg-planner ruling: setup error, not a src defect): the guard scenario uses a compiled orc_brute, not a bandit, because a fresh compiled bandit normally declines this fight. Assert conditions are unchanged; the scenario also asserts first that the attacker judges it can beat the shopkeeper.

Merged origin/main (16a5ac86d, includes 8d) 2026-12-24: divergence 2.284 -> 2.288 and ledger STRAT-377 -> STRAT-380 (rpg-planner; the old ids go to the due-goal-pass fix). `kernel_runs.jsonl` and the mechanism verification view were deleted on main (#1240, #1244) and main's delete is taken. Not verified after the merge.

Verify q384 and stale setup, 2026-12-24 (rpg-planner ruling): head 5481c2552, 6 unit reds, every other step green. `test_the_answer_follows_the_archetype_weight_and_the_relation_to_the_victim` used a `hero_guild` body as the trusted non-town holder; 8d (#1255) removed that faction's relationship row to `town_council`, so it scores 0.0 under the rule "a faction with no row gets 0". The setup now uses `forest_wardens` (same axes) and also asserts the `hero_guild` 0.0. Corpus grade reds: four NARRATIVE ones have known-red entries on main; COMBAT drifts (generated_frontier_3_42 s123 and frontier_living_world s123, under those entries, and frontier_extended s123, which has none) go to the SimQ confirm run over 8 draws; no pin edit.

## Test Summary

Final: q401, 2026-12-24, head a83c2fa4e (main merged): 84 of 84 passed over the branch's changed test files; no full sweep, CI runs that.

- Flat scene, real kernel, default flags, seed 42, with a no-attacker control: two guards take up the answer to the attack on the shopkeeper and are never farther from it than in the control, and get closer; without the orc nobody reports or answers.
- Town region scene: hearing only. The guards hear from beyond sight, and nothing is reported or answered without the orc. Their walking is not asserted: q393 showed they walk that way on their own routine, and q397 showed the near guard never answers there.
- The first report in the region scene is about the orc, because the shopkeeper strikes first; guards do not answer it, but it wakes them early, so they start their routine goal sooner (q397).
- q398: four blows on the shopkeeper in 80 ticks; the first with the middle guard out of hearing, the other three heard or seen and recorded.
- Guards do not strike an attacker they judge stronger (q348).

Earlier runs, kept for the record (superseded where they differ):

q335, 2026-12-23, head 6051ebc42 (accepted by rpg-planner): green. The two scenario tests passed; mutant 1 (the report writer returns the update unchanged) failed on the "learn of the attack" assert; mutant 2 (reports kept, not answered) failed on the walk assert. Trace: shopkeeper alive after 40 ticks.
Observation, not asserted and not diagnosed: the guards close by about tick 19, then step between x=1 and x=2 while the attacker stays at x=0 and hits again at tick 40. The trace had no attacker hp, so it does not show whether a guard ever hits it. A further trace is planned before the PR.
The older "not run" text below is superseded for the scenario only.

Result: not run (0 tests executed; no host slot). Written and parsed only: `tests/unit/engine/test_danger_reports.py`, `tests/unit/content/test_danger_settings.py`, `tests/architecture/test_danger_reports_have_one_reader.py`, `tests/mechanic_scenarios/test_town_answers_an_attack.py`. Static only: ruff on changed src files adds no new finding; the faction-verdict scan finds one new row.
- Region scenario (q357, 2026-12-23): the first cry the guards hear is the attacker's own (the shopkeeper hits the orc first, tick 1); the report about the shopkeeper is asserted apart.

## Files Changed

- New: `src/engine/danger_reports.py`, `src/content/danger_settings.py`, `src/domains/combat_engagement/real_combat.py`, `data/content/perception/danger_settings.yaml`
- Changed src: `core/cognition.py`, `engine/{checkpoint_fields,pipeline,scheduler,tactical,tactical_objective}.py`, `engine/access_audit/declarations.py`, `ai/goals/{scorers,live_record_route}.py`, `systems/strategic_systems/{entity_target_objective,intelligence,work_queue}.py`, `content/{schema,repository,matrix}.py`, `content_semantics/faction.py`, `domains/combat_engagement/phase.py`
- Data: `data/content/entities/entity_archetypes.yaml`
- Tests (new): the four in Test Summary
- Docs: `docs/mechanics/04_strategic_cognition.md`, `07_social_political_dynamics.md`, `content_usage_matrix.md`, `docs/guidelines/intentional_divergences.md`, `docs/parity_ledger/strategic_cognition.yaml`
- Staging (plan phase): `agent-working/staging_artifacts/TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT/{investigation,plan,test_plan,design_read}.md`

## Completion Summary

Step A is done: a damaging hit gives bodies that see or hear it a typed DangerReport, and their own scoring may answer it. Shown through the real kernel on a flat line with a control. Not shown: walking caused by the attack in a town region, any guard striking, any world measurement. All traces are seed 42. Step B and the unmet criteria are in TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK.
