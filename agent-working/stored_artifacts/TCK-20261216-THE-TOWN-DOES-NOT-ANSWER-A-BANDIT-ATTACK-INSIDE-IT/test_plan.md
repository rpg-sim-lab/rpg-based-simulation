---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-THE-TOWN-DOES-NOT-ANSWER-A-BANDIT-ATTACK-INSIDE-IT
artifact_type: test_plan
tags: []
---

# Test plan: the town answers an attack inside it (step A)

Nothing run. Tests to write after approval; slow/behaviour kits need host slots.

## Unit
- DangerReport writer: SEEN within sight; HEARD by a medium-hearing body inside 16 tiles and not beyond it (gate arithmetic, not executed); asleep and lodged excluded; merge by key, sourceless merge within the radius, upgrade in place when the source is seen; no report for a victim that does not cry (`cries_out` false), cap of `danger_reports_max` with oldest evicted and named, each of the four end causes, serialisation round trip, canonical dict unchanged for a body with none.
- Scorer: guard 14 tiles away holding a HEARD report proposes COMBAT_ENGAGE toward the report place; worker with low `defend_weight` does not; same inputs, different `defend_weight` data value flips the outcome (shows the rule has no kind key); closeness and relation factors (a town guard holding a report gets 0.8 on a hero victim, 0.3 on a merchant, 1.0 on a town worker; hostile holder 0.0); victim and source get no report; unknown source gives can-win 1.0; the report target id survives an in-place upgrade; a re-pointed project takes the candidate's score; a new report wakes a guard on another project; a guard on shift wakes and goes; a merchant on shift hears the cry, is not woken and is paid; invariant reported <= seen (factors load-checked to 0..1), ties go to seen; a seen hostile re-points the report objective to DEFEAT_ENEMY despite the lock; an emptied report closes the project.
- Target order: two answerers pick the same attacker; self-defence still first.
- Settings: load check refuses hear radius below sight radius; no literal for any value (grep test on the new module).
## Architecture
- One reader for reports (like `test_perceived_places_have_one_reader.py`); the writer applies through `cognition_bundle_set`; the scorer and observers write no state; negative controls for each (per the 1192 lesson: assert names exist and a scanned-files floor).
- No kind/role/name compare in the new code (K5 scan).
## Scenario (real kernel, small)
- Urban fixture: bandit hits shopkeeper; two guards 12 and 15 tiles away converge and a third at 18 (medium hearing) does not hear; a hero joins as part of that, not alone; the response ends when the attacker dies, when the place is reached empty, and on forget.
## Determinism
- Same seed twice gives the same hash with the feature on; a world with no attack gives the same hash as main (no report, no write).
## Kit cells to measure (host slot, later)
1. Urban s42 1000t: per hostile engagement inside a settlement region (design_read section 3), allied combatants on the same attacker within 100 ticks of its first hit (pre-registered: median >= 2; per hostile kill is a second table, not the criterion), share of hero engagements with an ally on the same attacker (>= 50%), report end causes (all named, open ones counted), preempted responses, forfeited shifts, answers split by the victim's faction, alive at 1000t against 10 of 30 (reported, not gated).
2. The anchor sample (behaviour PR moves pillars): re-measure the SimQ cells that #1139 moved, urban s42 cell 3 first.
3. Frontier and the herd kinds: wolves/herd with defend_weight 0 do not charge; perf cell (tick wall time with reports on, because #1203's seam already raised ticks up to 57%).
4. Hunger rows (food-touching standing rule): not expected to move; one per-day hunger row set as the standing check.
Measuring "same attacker" needs the attacker id on events; until the target_id ticket lands, use defender snapshots and tactical ATTACK records as q58 did.
