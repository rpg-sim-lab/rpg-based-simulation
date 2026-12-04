---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS
artifact_type: plan
tags: [progression, calibration]
---

# Plan: tune the levelling pace to the owner's target on the gate worlds (levelling step 3)

Plan only; nothing here has been run. Every run below needs its own S9 recorded by lead-planner-u24 first and a HOST GO from rpg-planner.
Findings and their evidence labels are in investigation.md; checks in test_plan.md.
Revised after rpg-designer's review (drafts/rpg-designer-levelling-step3-plan-review.md, sha256 ab774e7241500a3732653b7dcf78259dd8f593201f2bb2fafbacd768fe5c299e:
CHANGES, BLOCKERs 1-2 fixed here, SKIPPABLE 1-2 added, 3-4 left out per rpg-planner) and rpg-planner's balance stop. Base: main a0f5e471b4843b6ac92ef99fe46cbc95238c6738 (step 2 merged, #1052).

## 1. The target, from its sources

- Owner, #1045 7367991071: Q2 "A: steady (Recommended)".
- The option the owner picked (rpg-designer's pace read, drafts/rpg-designer-levelling-pace-read-and-options.md, sha256
  e3f3b1a76ebba8d1279e022b2d67ca292e76a3a756b12778d2d60e9796a21a33, Q2 A) says: "an active fighter reaches level 2 **within** about 1 game day (about 2500 t)
  and level 3-4 **within** a gate run; most bodies that fought at all gain XP; nobody reaches level 5 in a gate run".
- The lead's summary of the answer says "in about 1 game day". This plan reads the option text the owner chose: 1 day is an **upper bound** for level 2
  (decision D1 in section 3 asks for this to be confirmed, because it decides whether the target is reachable with data alone).
- The ask file the owner read, and the meaning recorded on #1045, say "**in** about 1 game day", which reads as a target. So D1 goes to the owner
  (rpg-planner, via the lead), with the designer's options (a), (c) and (b). Both (a) and (c) are pre-registered below.
- Values change in data/ only (ticket scope). Reach and combat numbers are information, never a gate (owner 11-26).

## 2. Definitions (fixed before the first read; the kit computes exactly these)

- **Cells:** the gate's 15 cells, tests/simulation_quality/rpg_gate/config.yaml: worlds urban_political, frontier_living_world, crowded_frontier x seeds 42-46,
  5000 ticks, run through the gate's own kernel (`tools.test_architecture.rpg_gate_run.build_kernel`), the same as trace v3 and AC 6.
- **Game day:** `TICKS_PER_DAY = 2400` (src/core/calendar.py:10), so 1 day = 2400 t and a gate run = 2.08 days. The ticket's "about 2500" is replaced by 2400.
- **Fight:** a body's `combat.fight_record` from the tick it opens to the tick it clears (step 2's FightRecordPhase). **Fought:** opened at least one record.
  **Fight survived:** a record that closed with a FIGHT_XP grant (alive at the close). **Fighting survivor:** fought and alive at the last tick.
- **Active fighter (per cell):** chosen from ALL bodies, alive or dead at the end: the most fights survived; ties go to more blow ticks, then the lower id.
  B1 and B2 read the **highest level it reached** (at its death or at the last tick; levels never fall), and its death tick is reported. The k rules read the
  combat XP granted to it up to its death or the last tick. The body with the most combat XP and the top 3 fighters by fights survived are reported beside
  it (information).
- **Judged cell:** a cell whose active fighter survived at least 3 fights. A cell with none is reported and not judged. The judged-cell count is fixed from the
  first read (I0) and stays the same set for every later iteration.
- **Combat XP:** FIGHT_XP plus KILL_REWARD granted, before the well-rested x1.5 (reported separately, as AC 6 did).
- **Dead bodies stay in the state** (inspected: nothing in src fills StateUpdate.entities_remove; investigation F10), so a death close is seen.

## 3. Feasibility: a decision before any tuning (D1)

XP is spent at each level-up (EvolutionSystem; investigation F2): the cumulative XP for levels 2/3/4/5 is 100/382/901/1701. The level factor divides a
body's XP by its own level against level-1 opponents (opp 1 / own L). At a steady fight rate, the time to level 3 is about **6.6x** the time to level 2,
and to level 4 about **22x** (investigation F3, arithmetic; inspected). So:
- "level 2 at about t2400" and "level 3 by t5000" cannot both hold with the current curve and level factor (it would need a ratio of 2.08 at most).
- With 1 day as an upper bound (section 1), level 3 by t5000 means level 2 by about t750 at a steady rate; AC 6 s43 shows rises at t962, t2157 and t3012
  (one cell), consistent with this shape. Level 4 by t5000 is out of reach for a steady rate under the current shape.

**D1 (the owner's, via rpg-planner and the lead; rpg-designer ruled (a), review section 1):** which reading does the tuning aim at?
- **(a) Recommended:** keep the curve and the level factor. Level 2 within 1 day is an upper bound; level 3 by the run end is the run-end target; level 4 is
  allowed but not required. Tuning is a scale on the two grants only (section 5). This is the owner's chosen option text.
- **(c):** keep "level 2 in about 1 day"; level 3 is dropped from the run target (rare in a run). The same data-only tuning aims the active fighter at
  level 2 near t2400. The literal reading of the first half.
- (b) Make level 2 land near t2400 and level 3-4 by t5000: needs a flatter curve (xp_curve_exponent from 1.5 to near 0) AND level_factor_min raised to 1.0
  (weaker opponents pay full). Both are data keys, but (b) changes the game: grinding weak opponents pays full, which the capability-progression review
  (docs/world_rules/capability-progression/capability-progression.md, PROG-05) names as a gap. It would need the designer's read first.
The I0 read gives the measured ratio of time-to-level-3 over time-to-level-2 for each active fighter, which confirms or corrects F3 before D1 is applied.

## 4. Pass/fail bands (proposed; rpg-designer and rpg-planner confirm or move them before I1)

Judged over the judged cells (section 2) unless a line says every cell. Pre-registered for both (a) and (c); the owner's D1 answer picks the set before I1.
The kit prints both readings' verdicts on every iteration; the summary verdict uses the chosen reading.
- **(a) B1, level 2 timing:** the active fighter reaches level 2 at t <= 2400 in at least 2/3 of judged cells, and at t <= 3600 (1.5 days) in every judged cell.
- **(a) B2, run end:** the active fighter's highest level reached is 3 or 4 in at least 2/3 of judged cells, and 2 or more in every judged cell.
- **(c) B1:** the median level-2 tick of the judged cells' active fighters is in [1800, 3000], and none is under 1200 (none missing).
- **(c) B2:** the active fighter's highest level reached is 2 or more in every judged cell; level 3 is information only.
- **B3, cap (hard):** 0 bodies at level 5 or above at ANY tick, in every one of the 15 cells. A single body fails it.
- **B4, breadth ("most fighters gain some XP"):** the share of fighting survivors with combat XP > 0 is at least 0.75 pooled per world, and at least 0.5 in
  every judged cell. ("Most" read as a clear majority; 0.75 is a proposal.)
- **Stops (not bands; any one stops the iteration):** untraced XP > 0 in any cell (the AC 6 trace); a fight-balance mismatch in any cell: per body,
  opened = survived + quiet_no_grant + opponents_gone_no_grant + death + open at the end (rpg-planner).
- Information only, never pass/fail: level-2 ticks below 600 (too fast); the top 3 fighters' level-2 ticks; the share of fighting survivors with combat XP
  >= 25 (a quarter of level 2); the active fighter's opponents by level (1 vs 2+, which bends the F3 ratio); deaths, kills, populations, wall time and the
  gate's rows.

## 5. Tuning method

**Keys that may move, all in data/content/progression/progression_settings.yaml:** fight_xp_base, kill_xp_bonus, fight_quiet_ticks, and under D1 (b) only:
xp_curve_exponent and level_factor_min. Unchanged in this ticket: xp_curve_base (it sets level 2's cost for everyone), band_weight, the band clamps,
level_factor_max, fight_xp_max_opponents, and every level-up gain (ap, hp, attributes, skills). Changing any of those needs rpg-planner's ruling first.

**Order:**
1. **fight_quiet_ticks, pre-registered window rule (designer BLOCKER 1):** gaps inside one record are capped by the close itself
   (fight_record.py: a record closes once tick - last_blow_tick >= fight_quiet_ticks), so they cannot show a split. The kit keeps each body's RAW blow stream
   (every blow tick and the opponents it involved), and the tabulator recomputes, for each window W in {30, 35, ..., 60}, the closes (a quiet close at
   last blow + W when the next blow comes more than W later; the recorded death and opponents-gone closes as they were) and the re-opens (a fight whose
   first blow is within 60 t of the previous close and shares an opponent with it). **New value: the smallest W whose pooled re-open share (re-opens /
   closes) is <= 10%.** 30 is kept if it passes; if even 60 fails, it is reported and not moved past 60. Also reported: the same-pair blow gap distribution
   (p50, p90, p95, p99, max, share above 60). It changes the fight count, so it is set in I1 together with the scale.
2. **One scale k on both grants, the 1:2 ratio kept:** from the previous iteration, k = 640 / (median over judged cells of the active fighter's combat XP at
   the last tick). 640 sits inside level 3's band (382 to 900) and far below level 5 (1701). New values: fight_xp_base = max(1, round(5 x k)),
   kill_xp_bonus = 2 x fight_xp_base. Levels feed back (+20 HP per level), so the next iteration re-applies the same rule to its own numbers.
   **Under (c):** k = 120 / (median over judged cells of the active fighter's combat XP granted by t2400), the same rounding.
   **Ruling at I1 (rpg-planner):** k scales the CURRENT fight_xp_base: the next value is round(current fight_xp_base x k), not round(5 x k); the 5 above was
   I0's base. (I2 = round(25 x 1.633) = 41, kill 82.)
3. **Only if B4 fails while B1-B3 pass:** move weight from the kill to the fight: kill_xp_bonus = 1.5 x fight_xp_base, then 1 x.
4. **Only if B3 fails in some cells while B2 fails in others** (cells spread wider than one scale can fit): stop and report. Under D1 (a) no curve key moves.

**Iterations and stop rule:** I0 is the read (current values). Then at most **3** tuning iterations, I1-I3, each one 15-cell run with its own S9.
- Stop at the first iteration that passes B1-B4: that iteration's values are final (no separate confirm run; its run IS the measurement).
- Stop after I3 if none passes: report the best iteration (most bands passed, then the closest B2 median) with its numbers; no value lands without
  rpg-planner's ruling.
- Stop at once and report if: a correctness-bar test fails on a candidate; B3 fails in some cells while B2 fails in others; or I0 shows a target needs a src
  change (for example a per-body XP cap).

## 6. Revert path (data only; the exact previous values, recorded in the ticket before I1)

The values on a0f5e471b, data/content/progression/progression_settings.yaml:
```
xp_curve_base: 100
xp_curve_exponent: 1.5
xp_required_at_level_zero: 100
fight_xp_base: 5
fight_quiet_ticks: 30
fight_xp_max_opponents: 3
kill_xp_bonus: 10
level_factor_min: 0.25
level_factor_max: 3.0
band_weight: {small: 1.0, medium: 1.5, large: 2.25}
band_factor_min: 0.25
band_factor_max: 3.0
```
Revert = restore this block (and the pinned test literals listed in test_plan.md section 3 with it), or revert the PR. No src change in this ticket.

## 7. Kit plan

- **Branch:** evidence/levelling-pace-kit, off evidence/fight-xp-kit 81daf7c8cc79f2cbe2d70d8cc93a4b2298d5cd9e, local only; never in a main PR. Cited by full sha.
- **levelling_pace_run.py** (one cell): built from fight_xp_signal_run.py (AC 6, 8e208f2b...), the gate's kernel and tick count. It reads, every tick and
  read-only: each body's `combat.fight_record` (open, opponents, dealt/taken, last_blow_tick, close), its level and evolution_points, and every XP grant by
  kind at resource_transactions (the AC 6 wrapper, unchanged). It writes one JSON per cell: per body fights opened/survived/closed by cause (quiet and
  opponents_gone with a grant; quiet_no_grant, opponents_gone_no_grant and death without), open at the end, the raw blow stream (tick, opponents), in-record
  gaps (censored; information), recorded re-opens, combat XP by kind and up to t2400, well-rested gains, the tick of each level reached, the highest level,
  the tick it stopped being present, its closed fights' opponent levels, alive at the end; plus wall time per tick (a flag only). The AC 6 trace (every gain
  matched to a grant) stays in, so a lost grant shows as untraced.
- **levelling_pace_tabulate.py** (read-only, no sim imports): the section 2 definitions, the per-cell table for AC 2, both readings' bands B1-B4, the two
  stops, the window rule (W = 30..60 and the chosen W), the distributions, the information lines (section 4), the L3/L2 ratio and both k suggestions.
- **levelling_pace_launch.sh:** the 15 cells in order, one at a time (one heavy job), `set -u`, the frozen venv, systemd-run MemoryMax=3G, busy_gate before each
  cell (rc 9 = STOP), a disk stop below 5G, a fresh `git archive` per iteration from a committed head, the script shas checked, and every rm written as
  `rm -rf "${D:?}/..."`.
- **Kit checks before I0's tabulation:** levelling_pace_tabulate_selfcheck.py takes a control cut from a REAL cell JSON (the first I0 cell's, under I0's
  S9) and one mutant per check: each band under both readings (skipped only when the real control already fails that band), the balance stop (one extra
  opened fight), and a split fight (a blow 40 t after a body's last blow, same opponent: one more re-open at W=30, none at W=60). No synthetic shape stands
  in for the real one; a synthetic cell was used only to check the code runs (executed, not evidence).
- **Where a run writes:** one fresh `git archive` per iteration at /mnt/data2/rpg-measure/levelpace/<label>/tree_<sha9>/. Each cell's gate kernel writes
  its run dir inside that tree (cwd-relative): .../tree_<sha9>/data/runs/levelling-pace-<label>-<world>-s<seed>, about 0.2-0.4G each (trace v3: 218M-427M;
  AC 6: 261M). The outputs go to /mnt/data2/rpg-measure/levelpace/<label>/out/. The worktree is never touched. One iteration is about 4-6G against about
  14G free, so without O2 only two iterations fit, and the launcher stops at its 5G disk line.

## 8. Checks that must stay green, and the owner asks known up front

- **Correctness bar (AC 4):** tests/unit/progression/test_fight_xp_correctness_bar.py and test_combat_xp.py's shape tests, plus the step 2 scope
  (test_plan.md section 2), on the final head. tests/tools is in scope now (the #1052 lesson).
- **O1, pinned test literals (owner ask, certain):** step 1 and step 2 pinned literal values that move with fight_xp_base, kill_xp_bonus and fight_quiet_ticks
  (test_plan.md section 3 lists the candidates; at least the first-guess pin and the 23/68/7/3 kill and fight literals). Any value change moves them.
  One ask with the full list, after the final values are known and the chain shows exactly which lines moved. Options to put to the owner:
  (i) update the literals to the new values, keeping the tests as independent hand-computed checks (recommended); (ii) rewrite them to read the data.
  The E3-style extractor fixture rows that hold xp_granted amounts need a regen (same as step 2's E3).
- **O2, run-data cleanup between iterations (owner ask):** after an iteration's report, delete that iteration's archive tree whole (its 15 run dirs are
  inside it) with `rm -rf "${D:?}/<label>/tree_<sha9>"` under `set -u`, logged first, keeping <label>/out. (done_checker --clean-data-runs does not apply:
  it targets a repo's own data/runs, and these are archive trees.) Alternative: one iteration at a time, waiting for the owner's delete batch.
- **O3, the gate (possible owner ask):** the gate baseline is rpg_gate_v2.json (recorded 2026-11-17 from main e72270894, stale after 2026-12-17). A faster
  pace gives levelled bodies more HP and stats, so outcome rows may move. The plan runs the gate itself (the CI workflow) on the final head. If a stop line is
  crossed, or the planner wants the tuned pace as the reference, that is a re-baseline and needs an owner ruling. Note the baseline goes stale on
  2026-12-17 in any case.
- Step 2's AC 6 trace (untraced = 0) is re-checked in every iteration by the kit.

## 9. Run sequence

1. D1 ruled; bands confirmed; O2 answered. 2. Kit built on evidence/levelling-pace-kit; shas to rpg-planner. 3. I0 (S9) on a0f5e471b values: report.
4. I1 to I3 as needed, each with its candidate values committed on rpg-tune-levelling-pace first (the run reads a committed, clean head), each with its S9,
   each reported before the next. 5. Final values: the chain (scoped tests + tests/tools + mypy + code-health) under a HOST GO, then O1 with the moved lines.
6. Ticket close-out, S10, PR, CI, the gate run (O3).

## 10. Acceptance criteria map

| AC | Where |
|---|---|
| 1 each run its own S9, each push its S10 | sections 7, 9 |
| 2 per-cell table: fought, share with XP, time to level 2 of the top fighters, max level, count at level 5+ | kit tabulator, section 7 |
| 3 values only in data/, old and new recorded | sections 5, 6 |
| 4 correctness-bar tests pass | section 8, test_plan.md |
