---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
artifact_type: plan
tags: [progression]
---

# Plan: fight XP carries levelling, and the kill bonus becomes small

Plan only; nothing here has been run. Every run needs its own S9 recorded by lead-planner-u24 first and a HOST GO from rpg-planner (host runs one at a
time; lane B is on urban). Findings and labels are in investigation.md; checks in test_plan.md. Shape: rpg-designer's A + B (design read b8f5a1b4).

## 1. Target, from its sources
- Ticket ACs 1-4; owner (a) #1045 7381041879 (the curve stays); design read section 3, T1-T5, pre-registered here before any data:
  - **T1, pace (a):** the step 3 kit's judged cells (all 15, fixed at step 3's I0) and bands B1, B3, B4 as registered in step 3. **B2 for this ticket:**
    highest level 3-4 for the active fighter in **at least 7 of the 10 crowded and frontier judged cells**; urban is information only (owner question Q1).
  - **T2:** "L2 within its first fight" (step 3's breadth_info definition) **at most 10**, pooled over the 15 cells (I1: 42).
  - **T3:** fighting survivors at level 2+ **at most 0.50 pooled in each world** (crowded, frontier, urban). Information: the share over every body alive
    at the end.
  - **T4:** 0 bodies at level 5+ at any tick in every cell (as B3).
  - **T5:** untraced 0 and balance mismatches 0 in every cell, **and every FIGHT_XP/KILL_REWARD grant's amount recomputes from its terms and cap**
    (recompute mismatches 0).
  - Information: level 2 before t600, "exactly one survived close at or before L2", the L3/L2 tick ratio.

## 2. The src change (shape B: one fight's factor sum is capped)
- **Data key `fight_xp_max_factor_sum`** in data/content/progression/progression_settings.yaml, **optional: a number > 0, or null for no cap.** Null is
  the exact revert to today's shape whatever the clamps. The design read's "9.0 restores today" is wrong: today's largest sum is 3 opponents x 3.0 x
  3.0 = 27.0 (investigation section 3).
- **Schema** src/content/schema.py `ProgressionSettingsDefinition`: `fight_xp_max_factor_sum: Optional[float] = Field(..., gt=0.0, strict=True, description=...)`
  (required key, nullable value, so a missing key is a load error, not a silent no-cap). Load-time validation: gt 0 by the Field; no other bound (a cap above
  the largest possible sum is a valid no-op, and the plan does not want a second place that knows the clamps).
- **Settings dataclass and loader** src/content/progression_settings.py: the field `fight_xp_max_factor_sum: Optional[float]`, read in
  `progression_settings()` like the others.
- **combat_xp.py:** `fight_xp(record, s)` computes `total = fight_xp_base x min(sum(level_factor x band_factor over the counted terms), cap)` when the cap
  is set, else the plain sum; rounds once (unchanged `_round_grant`). `_grant` gains an optional `factor_sum_cap` argument; `kill_xp` passes none (the kill
  bonus has no cap of its own, design read section 2 B).
- **XpGrant** src/core/update_models/resources.py: `factor_sum_cap: Optional[float] = None`, set on every FIGHT grant to the cap in force (None when the
  data says null) and None on KILL grants. **The recompute rule** (docstring, and the trace test): `amount = round_half_up(min(sum(t.base x t.level_factor
  x t.band_factor), factor_sum_cap x base))` where base is the terms' common base (every FIGHT term carries fight_xp_base); with factor_sum_cap None it is
  today's rule. Terms are unchanged, so every opponent still appears in the trace.
- **Durable state:** none. XpGrant is per tick only, never checkpointed, and read by no digest, checkpoint or event payload (investigation section 2).
  The new key is catalog data loaded at warm.
- No change to fight_record.py or combat.py: both pass `grant` through unchanged.

## 3. The kill tie (kill_xp_bonus = round(0.2 x fight_xp_base)): a data pair checked by the kit, not a derived value
- **Choice: keep `kill_xp_bonus` an independent data key and hold the tie in this ticket's tuning rule**, checked by the kit's launcher (STOP when the
  data under test has kill_xp_bonus != round half up(0.2 x fight_xp_base)), not in src or the schema.
- Why not derived (a ratio key replacing kill_xp_bonus): it changes the data contract that step 2 made law (Bible 01 section 5, the contract table,
  PROG-139), renames the key every kill test reads, and fixes 0.2 as law when the design read only uses it as a tuning constraint. The fallback C
  (design read section 2) may want the two untied.
- Why not a schema-validated pair: the schema would need the 0.2 as a second key or a hard-coded number; a hard-coded tuning number in src breaks the
  "every value is data" rule, and a second key is the derived option again.
- Cost: nothing in src stops a later edit from untying them. That is intended: after this ticket they are two data values with a documented relation
  (the YAML comment states it and its source).

## 4. First values and the tuning rule (design read section 4, pre-registered)
- **I1 (first guesses):** fight_xp_base 40, kill_xp_bonus 8, fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40, fight_xp_max_opponents 3 (unchanged).
- **Scale:** k = 640 / the median active-fighter combat XP over the judged crowded and frontier cells; base' = round half up(base x k), kill' = round half
  up(0.2 x base').
- **Order (rpg-designer's plan review, .claude/handover/drafts/rpg-designer-fight-xp-shape-plan-review.md sha256
  b122fe4fbe9b15d08e329925fcb7d76248169d0be9c2d91c08f06e3e0c012089, BLOCKER fix; accepted by rpg-planner).** Each iteration's result takes the FIRST rule
  that matches:
  1. T5 fails -> STOP.
  2. Spread stop: T4 fails in some cells while T1 fails in others -> STOP.
  3. T1 fails together with T2 or T3 -> STOP; the fallback is C, as a new design read.
  4. T2 or T3 fails -> lower the cap one step (1.5 -> 1.25 -> 1.0), base unchanged; if the cap is already 1.0, STOP and fall back to C.
  5. T1 or T4 fails, with T2 and T3 passing -> rescale the base by k at the current cap (k may be below 1; not limited to once);
     kill' = round half up(0.2 x base').
  6. All of T1-T5 pass -> stop: these are the values.
- **At most 3 iterations**; stop at the first that passes T1-T5. If none passes: report the best (most of T1-T5 passed, ties by T1) and stop; the
  fallback is option C as a new design read, not more tuning.
- Step 0 (the designer's split of I1's 42 first-fight level 2s) is **skipped**: the tuning rule tries cap 1.5 then 1.25 then 1.0 whatever the split
  shows, so the split cannot change the order of work; it would only explain the result. If no iteration passes, it becomes part of the C read.

## 5. Revert (data only)
- `fight_xp_max_factor_sum: null`, `fight_xp_base: 25`, `kill_xp_bonus: 50` (step 3's landed interim) restores af27dfe22's behaviour exactly; the code
  path with a null cap is today's formula. The moved test literals revert with the PR.

## 6. Kit (evidence/levelling-pace-kit, reused; a new evidence branch evidence/fight-xp-shape-kit off its last commit ffba8046)
- **run.py:** also record, per tick, each COMBAT XP intent's recompute check (amount against min(sum of terms, cap x base) rounded) and count mismatches
  per cell (`grant_recompute_bad`); record the settings' cap in the cell JSON. Everything else unchanged.
- **tabulate.py:** a new reading `t` for this ticket:
  - T1: B1, B3, B4 as step 3's reading (a); B2-T1 = highest level 3-4 in >= 7 of the crowded+frontier judged cells, urban printed as information.
  - T2: first-fight level 2s pooled (breadth_info's definition, moved into the tabulator so one file judges everything; breadth_info kept as is).
  - T3: fighting survivors at level 2+ per world, pooled, <= 0.50; the all-alive share printed.
  - T4: as B3. T5: untraced 0, balance mismatches 0, grant_recompute_bad 0, in every cell.
  - The step 3 readings (a)/(c) stay printable for comparison.
- **selfcheck.py** (amended after the kit was written; accepted by rpg-planner): the control is **a whole round's 15 REAL cell JSONs**, not one cell,
  because B2-T1 needs 7 of 10 cells and T2/T3 pool across cells (one cell could never pass B2-T1, so its mutant would always SKIP).
  - **B2-T1, T2, T3 are mutated in both directions:** a control PASS must flip to FAIL (B2-T1: the crowded/frontier active fighters to level 2; T2: 11
    fighters' level-2 tick to 1, before any survived close; T3: every fighting survivor's level_end to 2); a control FAIL must flip to PASS (B2-T1: those
    fighters to level 3; T2: the first-fight level-2 ticks removed; T3: survivors' level_end to 1). So each new check is shown to react whatever the
    control's own verdict is.
  - B1, B4, T4 (= B3): step 3's PASS -> FAIL mutants, applied to every judged cell; SKIPPED and printed when the control fails them.
  - T5: three FAIL mutants (untraced 1, a balance mismatch, grant_recompute_bad 1), each in one cell.
  - Step 3's quiet-window split mutant on the first cell with a blow stream.
  - A cell JSON without the recompute fields (step 3's) gets 0 / 0 in the control, printed.
  - Every Python step of the kit runs with -I -B (no kit/__pycache__).
- **launcher:** the kill-tie STOP (section 3); the cap value printed per cell.
- Kit self-tests on synthetic or real data need a HOST GO first (step 3's correction).

## 7. Run sequence
1. src change (section 2) plus its unit tests (test_plan.md section 2), on rpg-fight-xp-carries-levelling, with the data at I1's values.
2. Kit changes on evidence/fight-xp-shape-kit; the selfcheck under a HOST GO on an I0 cell JSON from step 3 (i1/out, REAL data).
3. I1 on the 15 cells (S9 + HOST GO); report; the next iteration only after the result reaches the lead.
4. Up to I3 by the rule. Each round's archive tree deleted only per the owner's answer to Q2.
5. The final values, docs, then the final chain (section 8), then the owner ask for the moved literals (Q2), the edits, the chain again, S10, PR.

## 8. Final chain scope (the standing rule after #1054)
- **The whole of tests/unit, tests/integration and tests/mechanic_scenarios, plus tests/tools**, each -m "not slow and not extra_slow".
- **The slow_xp set** (chain_levelpace_ci_gaps.sh 9f4dd945's 11 files), -m "slow and not extra_slow".
- **The defeat-window read**: step 3's levelling_pace_defeat_window_measure.py (ceb62ede) on seed 44 (the test's seed) and 42-46, on the final head, to
  show whether the corpus test's seed still has a DEFEAT by t400 and by how much.
- **The frontier_extended s123 200t read**: its PROGRESSION grade and score at the final values, stated in the PR (investigation section 6).
- mypy (codebase.gates.mypy_gate, count line or STOP), code-health with the row diff, tests/architecture.
- Same template as step 3 (busy gate per group, MemoryMax 3G, frozen venv, -B, own pt_ cleanup, head pin, data/runs cleaned by id).

## 9. Docs and ledger (same PR)
- docs/mechanics/01_entity_anatomy.md section 5 and docs/mechanics/attribute_progression_contract.md: the cap as law text, the recompute rule, the
  values; docs/parity_ledger/progression.yaml (PROG-139 support_boundary, or a new entry for the cap); docs/guidelines/intentional_divergences.md (a new
  entry, class Intentional Gameplay Change); docs/engine/known_limitations.md section 1.2 (the C-drift line resolves or is restated with the measured
  numbers). mechanisms.yaml content is rpg-planner's: flagged, not edited.

## 10. Owner questions (stated now, asked through rpg-planner and the lead)
- **Q1, T1's B2 on 10 cells:** judge B2 as "level 3-4 in at least 7 of the 10 crowded and frontier cells", urban as information, instead of step 3's
  "2/3 of all 15 judged cells". It departs from step 3's registered B2 because urban's fight count is its own ticket
  (TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3). Needs the owner's yes before I1's result is read.
- **Q2, the literal ceiling and the deletes:** (a) an O1-style ceiling for the moved test literals (test_plan.md section 3 lists the expected moves at the
  first guesses; the final list comes at the final values, each still an owner ask); (b) per round, after its result reaches the lead, delete only that
  round's archive tree (fightxp-shape/<round>/tree_<sha9>), as step 3's O2.

## 11. Acceptance criteria map
| AC | Covered by |
|---|---|
| 1 pace (a) | T1 (with Q1), T4 |
| 2 first-fight L2 well below 42; breadth below a plan line | T2 <= 10; T3 <= 0.50 per world |
| 3 every point traced; data-only revert | T5 (untraced, balance, recompute); section 5 (cap null) |
| 4 any test-expectation change is an owner ask | Q2; test_plan.md section 3 |
