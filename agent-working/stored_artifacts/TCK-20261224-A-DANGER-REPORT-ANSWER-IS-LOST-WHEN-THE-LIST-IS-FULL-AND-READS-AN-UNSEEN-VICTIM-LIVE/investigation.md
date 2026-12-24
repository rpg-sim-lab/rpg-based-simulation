---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE
artifact_type: investigation
date: 2026-12-24
tags: [cognition]
---

# investigation: TCK-20261224-A-DANGER-REPORT-ANSWER-IS-LOST-WHEN-THE-LIST-IS-FULL-AND-READS-AN-UNSEEN-VICTIM-LIVE

## What was found

1. **Eviction.** The report phase drops the oldest report over the bound without asking which one the body is answering. The answered report is often the oldest, because a body answers the first cry it hears. The answer is then abandoned by the report-gone rule.
2. **The victim's place.** The relation to the victim was asked at the victim's live position. It has no effect on the outcome: the relation is asked as `combat_engaged`, so its distance rule never applies. All 289 ordered faction pairs at 11 distances gave one verdict per pair; the control with `combat_engaged` off changed 14 pairs. So this is a read fix.
3. **Several attackers.** Merging two hits keeps the last hit's attacker set only, and four other readers want exactly that (felt swing, observed acts, tactical threat, last hit damages), so the merge stays as it is. `fight_blows` already keeps every blow of the tick with its attacker.
4. **Executors.** No difference between the sequential and the worker route was found with reports held.

A victim or attacker gone from the world has no faction left to read. Nothing in the simulation removes a body today, so it is a Limits line (planner's ruling).

The strategic pass runs after the report phase, so an answer chosen this tick is not yet in the state the phase reads. A report can still go on that one tick (Limits line).
