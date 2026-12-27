---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK
phase: inprogress
date: 2026-12-24
tags: []
---

# TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Title
Town defence step B: a defender waits for company, stands against a stronger attacker, and keeps the fight while blows land

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 15; src 150-350; layers 3

## Request Summary
Split from TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT when that ticket closed on step A (rpg-planner 2026-12-24). The owner moved step B into the scored brain's second slice (#1093 8025134361): "town defence step B's defender is the next slice, ahead of food, sleep and the rest. The two step B rules (7990181556) wait with it." Until then guards come to a raid but do not strike a stronger attacker.

## Scope
Copied word for word from TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT:

  - Step B's side strength (own-side company) moved to TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT (rpg-planner 2026-12-26). This ticket is the defender's weighing, waiting for company and report renewal only.
  - Step C (only if measured answerers arrive and die one at a time): a DEFENCE group contract.
  - Pre-registered pass: median allied combatants on the same attacker within 100 ticks of its first hit is 2 or more; at least 50% of hero engagements have an ally on the same attacker; every report ends by a named cause. Deaths and the alive count are reported, not gated.

Added by rpg-designer's ruling of 2026-12-25, after a goblin killed 14 of 16 townspeople one at a time:

  - It takes TWO companions within 4 tiles, so three bodies. They need not be fighting already; otherwise everyone waits for the first.
  - A body that answers a live report and cannot win alone waits in view, more than 4 tiles off, until enough companions are there or the report ends. If the attacker comes at it, the ordinary comparison decides. Without this, helpers turn back one by one as soon as they see the attacker, and never gather.
  - No body holds a fight goal it will not act on. Approaching, waiting for the next swing and waiting for companions count as acting.

Added by the owner's ruling of 2026-12-25 (#1093 8067514804 item 7; it changes the 300 ticks of 8030563932), in rpg-designer's wording:

  - A hit the body itself lands on the reported attacker renews its own report, as a seen strike does: the 300 ticks count from the last strike by either side.
  - Only a hit that lands, and only on the named attacker. Missing, chasing or threatening renews nothing.
  - It renews the report of the body that hits. Others need to see the attack or hear a cry, as today.
  - It renews time only. Whether to go on fighting is weighed each time, so a losing defender still leaves.
  - This is the whole of TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT; that ticket closes with this one.

Added by rpg-planner 2026-12-26: a strike by the attacker that the holder sees or feels renews the holder's report (today's code does not when the holder is the victim). `cannot_win_factor` stays 0.5, so a far guard may not come. This work goes after the help-values change.

Carried over, not met by step A: the measurement before readiness (old scope items 2 and 6: per hostile kill, how many same-faction or allied combatants were within alarm range, how many moved toward the attacker, and the size of the fight; then the anchor sample and urban s42 1000t population against the 10-of-30 baseline).

Before the merge: CI, one real-kernel scenario with a control, one review (#1093 8024911069). The measured criteria below are read from the daily batch on main and at the milestone, not before the merge.

## Out of Scope
- Changing faction hostility data or the number of initial bandits.
- The scored brain's first slice (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA); this step is the slice after it.

## Acceptance Criteria
- [ ] When a hostile kills inside a town, combat-able members of the attacked faction and its allies within the ruled range move to engage, shown in the executed measurement as more combatants per hostile engagement than the post-#1139 baseline.
- [ ] Three helpers that arrive at different times end up striking together; one alone never does (real kernel, at least two kinds).
- [ ] Own hits at ticks 250 and 500 keep the report alive at 700; with no hit after 250 it is forgotten after 550; a defender with low health flees at 400 in spite of its hits.
- [ ] Heroes in town meet a town-killing hostile as part of a group, in the scenario test and in the measured runs.
- [ ] The ONE re-anchor's cell 3 (urban s42 1000t ECONOMY) is re-anchored after this lands, with a label citing this ticket.

## Related Tickets
- TCK-20261226-A-BODY-COUNTS-ITS-OWN-COMPANIONS-WHEN-IT-JUDGES-A-FIGHT (child: own-side company)
- TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT (step A, done)
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
- TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK/
- agent-working/stored_artifacts/TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT/

## Related Code Areas
- src/engine/danger_reports.py
- src/engine/power_judgement.py
- src/engine/tactical_threat.py

## Assumptions / Open Questions
Known limits of step A that step B must answer, copied word for word:

- KNOWN LIMIT (rpg-planner 2026-12-23; also goes in the PR body): a guard answering an attack can be pulled off it by a `resolve_blocker` project on a `block_no_partner_*` entry, which then displaces `combat_engage` (read from the q343 trace, head 6051ebc42). Held as TCK-20261101-A-NO-PARTNER-BLOCKER-IS-RE-CREATED-EVERY-TICK; it does not block step A.
- KNOWN LIMIT (rpg-planner 2026-12-23, after rpg-designer's read; this sentence also goes in the PR body): Guards come, but do not strike an attacker they judge stronger: they leave by the safety retreat, and while beside it their watch posture withholds the attack. Evidence: q348 region scene, full_s42 and full_s43 only; the other valid runs hold no attack on the town. Cause: every body there has safety_pressure 0.9 from its need and drive profiles, above the 0.75 line (`tactical_threat.py:44`), so a present threat term makes it retreat (`tactical_threat.py:125`); a guard is outmatched at 1.5 of 1.5 and no check counts its own companions. No claim that the town defends itself. The cause goes to rpg-designer for step B.
- WILD ATTACKERS (2026-12-24): a guard never strikes a wild creature that attacks somebody else, at any strength, because of decision 47. That is its own ticket, TCK-20261224-A-GUARD-THAT-CAN-WIN-REACHES-THE-ATTACKER-AND-WALKS-AWAY-WITHOUT-STRIKING; step B keeps the attacker a guard judges stronger.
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
No new field or record. One new value of the stored held intent, `HeldAction.WAIT`, subject the body waited on; key: the holding body. Written and cleared only by `with_intent`, as every held action: set when WAIT wins the comparison, replaced or cleared by the next comparison, and not about a body that is no longer perceived. It is saved and in the state hash with the held intent. A landed hit on a reported attacker moves only `DangerReport.last_tick` of the striker's own reports, and a hit by the named attacker on the holder moves it too (ruling of 2026-12-26); `DangerReportPhase` stays the one writer. Clocks: the existing 300-tick report memory and `since_tick` of the held intent; no new timer. The company count is worked out each time and not stored.

## Problem
Guards come to a raid and leave again by the safety retreat: nothing weighs that they are defending, and a lone helper gives up on sight instead of waiting.

## Approach
The brain's second slice: a defender term on resolve, a scored WAIT for company, and renewal of a report by landed hits. Own-side company lands first on its own ticket.

## Revert Path
Revert the PR that lands it. A save that holds `HeldAction.WAIT` then no longer loads.

## Implementation Notes
Paused by owner #1093 8086210617. Carried over from PR #1411, to do when this ticket is built: rename `_cornered_by` in the strike ranking of `decide`; give the walled row of the cornered-body scene an assert that can fail.


## Test Summary

## Files Changed

## Completion Summary
