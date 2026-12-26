---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
artifact_type: report
tags: [cognition]
date: 2026-12-27
phase: open
---

# Design-fit review: ambition, plan and weariness records together (before slice 5)

Architecture-reviewer, design-fit mode, read only, 2026-12-27. rpg-planner's answer: accepted; findings 1 to 6 go into the slice's plan before code, and slice 5 is cut into the four pull requests of section 7.

**Verdict: FITS WITH NOTES.** The three parts, their seams and "one owner per record" are sound, with no one-use-case coupling in identity or key. Findings 1-6 must be in plan.md before code.
READ = I opened the file. INFERRED = my conclusion. Nothing was run. Code is the worktree at HEAD 12f5775a7 (`src` same as main 99015241e). Quests = a702cf33b. File:line items are READ.

**1. The five records**
- Ambition: right home (StrategicComponent), one writer. Create it in slice 5, not 6 (finding 6).
- Weariness: its own record, not the `boredom` field (finding 7).
- Plan + steps: right home. Drop the stored pause cause and any ACTIVE/PAUSED status: the step project already says it (`status`, `suspended_since`). Keep accumulated paused ticks.
- Step project: exists. One link only, `ProjectState.plan_ref`; drop `Plan.step_project_id` (design section 3).
- Failed target: not needed as a record (question 1).

**2. Held quest: what is already built**
- Built: a record opened first and then bid for, its own clock, resume, a walk that re-aims (`walk_at`, `_named_or_kind_record`). A plan step follows this pattern; do not build a second clock switch, re-aim or resume path.
- `runs_own_clock`: reuse, true while `plan_ref` is set. `identity_target`: not reusable as it is (finding 1).
- A quest inside a plan: the QuestState IS the step project (it inherits `plan_ref`), with its own deadline. Never wrap it in a second project.

**3. The brief's four questions**
1. Neither. Navigation experience means "could not reach this tile": keyed by tile and purpose, reviewed after 10-100 ticks, cap 8 (navigation_experience.py:68-91, navigation_experience_settings.yaml). It cannot say refused, fled or gone. `resting()` already derives "leave this target alone for 2400 ticks" from ended projects (errand.py:75-79). Generalise it to any project's target and failure ends.
2. On the ambition. Weariness is dropped at 0 and outlives the aim. Accrue from max(last new thing, last weariness change, adopted), or two plan ends count the same days twice.
3. Worth it, but the reason is overstated: `FieldRule.replaces/upgrade` (checkpoint_fields.py:46-47) makes field-to-many a one-row migration. Do not put the limit in data while the code handles one: a 2 would be accepted with undefined behaviour. Use a tuple and a code constant 1.
4. Order plan, ambition, then at most one new plan: agreed. The pass can run twice in one tick (`choose_after_end`, goal_end.py:99-108), so "at most one" must hold across both runs, and `_staged_view` (goal_end.py:43-53), which lists its fields by hand, must overlay ambitions, plans and weariness.

**4. Does "surely resumes" hold? Not today, not even after #1438** (findings 2, 3, 4).

**Findings**
1. **Routing by kind kills steps.** A step must keep its goal's own kind, because arrival and completion read it (arrival.py:26, intelligence.py:1134, guild_join.py:100). So the harvest scorer naming a nearer node finds the step as "the record of its kind" and supersedes it (live_record_route.py:230-232, 262-268). With `identity_target` set, even the same node mismatches. Change: a typed `GoalScore.project_id`, set by quest and plan bids. Route by it first; `same_kind_record` skips a record owned by a plan or quest unless named; the step's own goal at the same target merges into the plan's bid (higher counts) before ranking.
2. **Project places.** Places = 1 + mind//5, x0.8 above hunger or sleep debt 40, x0.5 above 70, at least 1 (cognition_capacity.py:23, 42-48): two places become one at hunger 41. The trim then deletes the lowest-scored record with no end (capacity_enforcement.py:90-94, patches.py:577). At one place, #1438 leaves out every goal without a live record except an escalated need, COMBAT_RETREAT included (live_record_route.py:199-203, intelligence.py:1282-1292); tactical flight still works. INFERRED: a body holding a step all day would rarely start anything else. Change: the one step project sits outside both the count and the trim, like the need exemption (strategic.py:645-661). Side note for quests PR 2: a held quest takes a counted place, so a one-place body has the same block for up to 4800 ticks. Check before merge.
3. **Contradiction on expiry.** The brief says a paused step project may expire and be remade; ticket C2 says it does not expire. Take C2: `SUSPENSION_TTL_TICKS` is 200 and `runs_own_clock` solves it. Still remake a step whose record is missing.
4. **One errand per step is a filter, not only a count.** The bid is 37.5 at strength 0.5 and gathering beside a node bids up to 50 (scorers.py:58), so a bid alone never guarantees return. Once the count is used, leave other goals out beside `left_out` (intelligence.py:1283), with trace reason `errand_used`. Which goals always pass (needs, danger) is a data column per goal. Apply it to detours too: they bypass the competition (intelligence.py:1213-1241).
5. **"One plan_transition called by the switch and suspend code" no longer fits.** Projects end or suspend in at least 10 places, several outside the strategic pass (tactical.py:110, events.py:108, lodging.py:120, guild_join.py:84, actions.py:129, quests.py:87-111). Change to pull: at the start of the strategic pass the plan reads its step record's typed end. Table 15.4 is wrong for "ended_by None, ABANDONED = trim": a trim deletes the record; untyped ABANDONED is five rejections (intelligence.py:1094) or a dead shop (:1203), both real failures. Type both first. New ends: OVERDUE and FLED; FLED is written where flight suspends (tactical.py:118-125) when the step's own target is among the bodies fled from.
6. **Consecutive failures live on the ambition, which arrives in slice 6.** Slice 5 would hold the count on the plan and then move it. Create a minimal Ambition in slice 5 (kind, target, strength, adopted tick, last-new tick, failed in a row) from the one default data row. Slice 6 then adds only the draw.
7. **Brief and tickets disagree on weariness.** 7a, 7b and A.3 say reuse `boredom`; the brief says its own record. `boredom` is Dict[str, float] keyed by goal kind and always hashed (canonical_strata.py:51). Use a new field, omitted while empty; 7a leaves `boredom` empty and still emitted. Amend 7a, 7b and A.3.
8. **A paused plan has no end.** Overdue excludes pauses, and the brief dropped section 3's `plan_pause_limit`. Restore it (data).
9. **`done_when` is authoritative, not the project end.** A harvest project "completes" when the node closes (intelligence.py:1134-1141), not when enough is gathered. The plan ends the project when `done_when` holds; a COMPLETED step whose test does not hold is a failed attempt.
10. **Detour resume** takes the first suspended project (intelligence.py:1060). It must resume the interrupted one, or the step loses its turn.
11. **Removal list.** CommittedIntention: a reader, no producer found; remove the reader, keep emitting `[]` (15.2). AmbitionProfile: keep its empty hash entry. `goal_queue` is NOT unused: campaigns/plan_revision.py writes it between episodes. Only the scoring.py:300-306 bonus looks unfed (no caller outside campaigns found): remove the bonus, leave the campaign record, correct the brief.
12. **Second cases.** No goal sells yet (TCK-20261225-A-BODY-WITH-GOODS-... is open) and `ErrandAct` has only LOOK, so "gather and sell" is blocked until that lands. Build "hold land" first; its walk goal exists.

**5. Coupling test (INFERRED, with findings 1, 2, 5 applied)**
Gather and sell: fits, after selling lands. Hold land: fits as N rounds; needs an "unfed for some days" end later (A.8). Take a quest: fits, the quest is the step. Second territorial species: a data row only (own_land_scorer.py names no species). Seams: none names one use, except `identity_target` until finding 1.

**6. Cost and seeds**
- Checkpoint: append LAST with a FieldRule each: ambitions, plans, `plan_ref` (weariness in 7b). Omit while empty, as `ask_again_at` does (canonical_strata.py:55).
- Hash: unmoved by the fields alone; it moves for every body with a default aim once plans go live, as expected with no off switch. Paused time and weariness are value plus tick, so no per-tick writes.
- Seeds: slice 5 draws nothing (best value, tie by template id). `rng_sub_ids.py` does not exist yet; C0 must land before slice 6. Section 15.1 reserves only AMBITION_DRAW: add PLAN_DRAW and FAILURE_ANSWER blocks, since all three can fall on one body and tick.

**7. PR cut, in order (one or two sittings each; sizes INFERRED)**
1. **A goal names the record it pursues.** Findings 1, 10, 11; type the two untyped ends. No new record. Shown by: another node's bid no longer ends a named record; a detour returns to the project it interrupted.
2. **A wolf keeps a plan to hold its land.** Minimal Ambition from the data row, Plan, `plan_ref`, pull-based transition, bid, exempt place, no expiry, pause limit, death clearing, inspector view. Any failed end fails the plan. Shown by: interrupted by hunger and by danger, it resumes at the same step; the control does not. Two full sittings; the largest.
3. **One errand per step, and a person gathers and sells.** Finding 4, `done_when`, targets from known places, the material need for an unknown input (C2 criterion). Needs the selling goal; if that is late, ship the errand rule with "gather, then visit a known place".
4. **A step can fail for four reasons.** OVERDUE, FLED, seen gone, blocked or refused; target skipped for a day through the generalised `resting()`; failures counted on the ambition; resume-rate and chain-depth counters. One test per reason with a control.

**Principles** (design_principles.md): P2 met if finding 4's pass list is data. P3, P5, P7 met. P6 met after finding 1.
**Not checked:** wolf and person mind values in a compiled world (they decide how often finding 2 bites), and live frequencies of any of this.

## Correction, 2026-12-27 (rpg-planner)
Finding 2 reads the capacity formula as live. It is not: nothing in src calls it (TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER), so every body has three places at any hunger. The exempt place for a plan stays in the design, because the trim deletes a record without an end when a body holds more than three, and because the formula is to be connected before slice 6.
