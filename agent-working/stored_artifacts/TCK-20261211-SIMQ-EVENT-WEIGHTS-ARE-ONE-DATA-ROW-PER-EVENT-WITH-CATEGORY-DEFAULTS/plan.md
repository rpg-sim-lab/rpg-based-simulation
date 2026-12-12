---
status: historical
artifact_type: plan
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
phase: done
date: 2026-12-11
tags: []
---

# Plan: one data row per event, category defaults, rate normalisation, per-event cap

Plan only, no code. Facts are from the audit (lane B 743c0a2a1, inspected) plus a read of `weights.py`, `scorers/__init__.py`, `pillars.py`, `quality_report.py`, `test_grade_regression.py`.

## 0. Shape of today's code (why the plan has two parts)

- Weights are *rule* keys (150, flat yaml, one section per pillar), looked up by name inside ten hand-written scorers (`self.weights["xp_active"]`). One event can hit different rules by payload or state (`demographic_birth` gives `demographics_active` or `demographics_dormant`; dormancy rules are time-gated and stateful).
- Pillars are code: the `PillarId` enum (`pillars.py:7`), `PILLAR_MIN_EVENTS`, a metadata dict, and `build_all_scorers` (`scorers/__init__.py:10`) list all ten.
- So "one row per event" covers the **plain event-to-delta rules** (most positives). **Stateful rules** (dormancy, streaks, time gates, once-per-run penalties) keep their scorer code but take their number from a data row too (a row with `kind: gate`, see 1).

## 1. Data-row schema: `config/simulation_quality/event_weights.yaml` (replaces `scoring_weights.yaml`)

```yaml
categories:            # the default number, shared by all pillars
  routine:     1.0
  notable:     3.0
  significant: 6.0
  milestone:   12.0
  landmark:    40.0
  minor_fault: -2.0
  fault:       -8.0
  dormancy:    -15.0
  violation:   -30.0     # hard-law class; own cap (3)
pillars:               # section 5
  PROGRESSION: {min_events: 5, weight: 1.0, rate: 1.0, ...}
events:                # one row per (pillar, event type, rule)
  - {pillar: PROGRESSION, event: level_up,    rule: level_milestone, category: landmark}
  - {pillar: PROGRESSION, event: xp_granted,  rule: xp_active, category: routine, per: {payload: xp_amount, divisor: 10, min: 1}}
  - {pillar: WORLD, event: demographic_birth, rule: demographics_active, category: routine}
  - {pillar: WORLD, event: demographic_birth, rule: demographics_dormant, category: dormancy, kind: gate}
  - {pillar: X, event: y, rule: z, category: notable, weight: 5.0}   # own number only when it differs from the category, with a one-line reason
```

- Row key = `(pillar, event, rule)`; `weight` optional (default = the category's number); `kind: event|gate` (gate = applied by scorer code when its condition fires); `per:` is the one existing in-rule scaling (xp), now data.
- The repeated rule keys (`ecology_cycling`, `ecology_broken`, `knowledge_economy_active`, `omniscience_collapse`, `knowledge_rot`, `subjective_divergence`) stop being a lookup problem: the key is `(pillar, rule)`. `ScoringWeights.__getitem__` bare lookups go away.
- Scorers change from `self.weights["xp_active"]` to `self.weight("level_up", "level_milestone")` (a lookup on the row table). The scorer's *logic* (which rule fires) is untouched, so the diff is mechanical and reviewable per file.
- Load-time validation (pydantic, as today): unknown category, duplicate key, a row whose pillar is not declared, a `weight` equal to its category's number (redundant), all fail.
- The 150 rules fall into about 9 clusters already (1, 2-3, 4-6, 8-12, 15-25, 40-75; dormancy -5..-25; violations -30..-50), so most rows drop to a category; rows that keep an own number are listed in the PR with a reason.

## 2. Normalisation and cap (formulas)

Today: `norm_p = raw_p / D_p`, `D_p = tick` or `max(tick//4, last_event_tick)` when the pillar has data (`quality_report.py:115-127`), raw = sum of deltas, no cap.

New, per pillar p, per event row r with contribution c_r = weight_r (times the `per:` factor, min 1):

- **Per-event cap:** `c'_r = sign(c_r) * min(|c_r|, cap_cat)`; `cap_cat` = `event_cap` for every category (default 40: the largest legitimate single event today is 40-75, so only `pillar_trait_milestone` 75 and `species_evolution` 50 bind) and `violation_cap` (50, so `conservation_violated` -50 stays). The `xp_active` factor is capped by the same rule (it is the only unbounded one).
- **Rate normalisation (amended 2026-12-11, rpg-planner review):** no hand constant per pillar. Each positive event row carries `rate`: its expected firings per 100 ticks in a healthy world, a measured value in data (default by category when unmeasured). With `c'_r` the capped contribution of row r:
  - volume `V_p = sum over positive rows r of p: (rate_r / 100) * |c'_r|` (expected weight per tick if every row fires at its rate; fault and gate rows are excluded: a fault is not capacity);
  - `norm_p = H * (sum over fired events c') / (D_p * V_p)`, `H` = one shared constant in `grade_thresholds.yaml` (0.5, the A line): a world that fires every row at its declared rate lands exactly on A.
  - Property: a new row that behaves like an existing one (same `rate`, same `c'`) adds the same to numerator (when it fires) and to `V_p`, so the pillar score stays about the same. **Property test:** take a pillar with rows `{A}` and a stream where A fires at its rate; add a copy row `A'` with the same rate and weight, and a stream where both fire at that rate; assert `|norm_with - norm_without| < eps` (eps = 5 percent of the A band width, 0.025); also a row with rate 0.. an absent row changes nothing. A row that never fires in practice lowers the score (it raises `V_p`), which is the intended signal that the declared rate is wrong; the dead-rule settlement (4) removes such rows.
  - `D_p` keeps today's definition (tick, or `max(tick//4, last_event_tick)` when the pillar has data).
- Order: cap, sum, divide. No pillar-level cap (the S band is open on purpose).

## 3. How today's x2-x5 multipliers map in (amended)

The multipliers (ECONOMY x4, PROGRESSION x5, INFORMATION x5, WORLD x2; TCK-20260713-SIMQ-SCORE-CEILING-FIX) compensated an un-normalised scale. They do not become constants: the volume `V_p` of section 2 replaces them, from each row's measured `rate`.

- **Step 1 is grade-neutral (identity-proven):** rows carry **today's numbers verbatim**, no categories, no cap, no `V_p`; the old formula stays. A test replays all 150 rules through the old and new lookups and asserts identical deltas, and the recorded corpus event streams score bit-identically. No anchor moves.
- **Step 2 and later move grades:** categories, cap, `V_p` from measured rates (a measurement run over the corpus gives each row's `rate`; host slot asked), then the one re-anchor. A row keeps its own number only with a one-line reason; no per-weight fine-tuning.

## 4. Missing-row check and the 14 no-emitter rules

- **Check (static, test + CI, no run):** `tests/simulation_quality/test_event_weight_rows.py` collects every `event_type` literal the extractors and shapers emit (AST scan of `src/observability/extraction/`, `event_shapers.py`, `src/engine`, `src/systems`, the ledgers) and asserts each has a row in some pillar or sits in an explicit `unscored:` list with a reason (`wound_sustained`, `stamina_changed`, `biological_state_changed`, ... with a pointer to the ticket that will score it). A new event type with neither fails. Second assertion: every row's event has an emitter or is in `dormant_declared:` with a ticket. The scorers' `EVENT_TYPES` tuple is generated from the rows, so a row and a listener cannot drift (today they are two hand-kept lists).
- **The 14 rules (audit list):** `project_started/completed/abandoned`, `strategic_goal_changed`, `knowledge_default_fallback`, `combat_hard_law_violation`, `attrition_threshold_crossed`, `gold_transferred`, `conservation_law_violated`, `quest_started`, `quest_failed`, `camp_constructed`, `spawn_occupancy_violation`, `world_hard_law_violation`.
  - **Settled by reading (no run), first:** for each, find the emitter path outside a literal (dict-built event types, `hard_law_monitor` routing, `quest` modules). Expected: the three `*_hard_law`/`occupancy`/`conservation_law_violated` come from violation records and need only their route confirmed.
  - **Needs a run (ask rpg-planner for a host slot, short):** count each type in `simulation_events.jsonl` over 3 corpus worlds x 1 seed x 1000 ticks (the existing audit-mode run outputs if the archives are still there, else one fresh run each). Rule: seen at least once in any world = keep and give it an emitter test; never seen = delete the rule, or keep it as `dormant_declared:` if it is a violation that must stay zero (those stay: zero is their target).
  - Outcome table goes in the ticket (event, found in, count, decision).

## 5. Adding a pillar is a data-only change (the SURVIVAL case)

- Move the pillar list into the yaml `pillars:` table: `{id, min_events, weight, rate, description, phase_anchors}`. `PillarId` is built from it at import (`Enum("PillarId", ...)` from the yaml ids), `PILLAR_MIN_EVENTS` and the metadata read the same table, and `build_all_scorers` builds one **`TableScorer`** per pillar that has no hand-written scorer class: it listens to the pillar's rows and applies `weight x per x cap`.
- Hand-written scorers stay for the ten existing pillars (their stateful rules need code) and are found by a name table; a pillar with rows and no class gets the `TableScorer`. So SURVIVAL = one `pillars:` entry + its event rows + (optionally) a gate rule list, with no change to `pillars.py`, `scorers/__init__.py`, the hub, the report, the persistence or the API. Code is needed only if SURVIVAL has a time-gated or streak rule, and then it is one small scorer class registered in the name table.
- Everything keyed off `PillarId` elsewhere (report, `quality_hub`, `persistence`, API routes, the anchors fixture) is checked by a test that iterates the table, so a pillar added in data shows up in all of them. I will grep every `PillarId.` use and every hard-coded `"COGNITION"`-style string list in Step 1 and list the ones that need to read the table (known: `simq_ceiling.py`, `FLAG_GATED_PILLAR_CEILINGS`, `score_ceilings.json`, the anchors fixture, `calibrate_simq.py`).
- The new pillar's own anchors: it appears in the grade-regression fixture as `no-data` until its events exist (the existing no-data anchor shape), so adding it breaks nothing.

## 6. Anchors that move and the 8-seed re-anchor plan

- Step 1 moves none. Step 2 can move any of the 81 keys in `tests/simulation_quality/fixtures/grade_anchors.json` (10 pillars each, 810 cells; most are within a band already), plus the corpus grade-stability tests in `tests/unit/worldassembly/test_corpus_diversity.py` (about 27 tests; the named pillars: COGNITION 6, NARRATIVE 6, SOCIAL 5, COMBAT 3, WORLD 3, ECONOMY 2, PROGRESSION 1) and `score_ceilings.json`.
- Plan: (1) before Step 2, run a **dry replay** over the recorded event streams (no engine) of the Step 2 table to list which (key, pillar) cells leave their band; only those need runs. (2) For each, the 8-seed method (TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS...): 8 seeds in audit_mode, anchor = 8-seed mean, via `tools/test_architecture/simq_reanchor.py` (two identical isolated runs per key, provenance table), with an owner ruling per `baseline_change_policy.md`. (3) The PR names every moved cell with before/after and the provenance file. (4) Host cost: fast keys are 200t; the 1000t keys are slow; I will ask rpg-planner for a slot and a tick budget after the dry replay gives the count.

## 7. Test scope

- New: `test_event_weight_rows.py` (missing row, dead row, unscored list), row-schema validation tests, old-vs-new delta replay for all 150 rules (Step 1, then removed after Step 2 lands), cap and normalisation formula tests (a table-driven test incl. the xp factor and a violation), a pillar-added-in-data test (a fixture yaml with a toy pillar flows through hub, report and persistence).
- Existing, run before the S10: `tests/simulation_quality/` (all), `tests/tools/test_score_ceilings.py`, `tests/tools/test_corpus_registry.py`, `tests/tools/test_evaluate_simq_scenario_scope.py`, `tests/unit/tools/test_simq_audit_gaps.py`, `tests/unit/worldassembly/test_corpus_diversity.py` (fast part), every test naming `scoring_weights`, `PillarId`, `build_all_scorers` (grep), `tests/architecture`, mypy, `make code-health`. A value-change ticket also runs `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools` before the S10 (standing lesson from #1052, #1054). No pytest during a measurement run; slot asked first.
- Docs in the same change: `docs/simulation_quality/quality_scoring_contract.md` (7.1 "Adding a New Pillar" becomes the data steps), `docs/guides/simulation_quality.md` ("Adding a new scoring rule"), `docs/event_ledger/` (an entry per event: row, category), the `simq-dev` skill text.

## 8. Order and PRs (amended)

- **PR 1 (grade-neutral, merged first):** (a) row table + loader + scorers read rows (identity test); (b) the static missing-row check, with `unscored:` and `dormant_declared:` lists seeded by reading (the 14 rules settled by reading only; run-based deletion waits for PR 2); (c) the pillars table, `PillarId` from data, `TableScorer`, and the toy-pillar test, so SURVIVAL (ticket 2) ports onto it right after PR 1 lands. Nothing in PR 1 changes a grade.
- **PR 2 (moves grades):** the rate measurement, categories, cap, `V_p`, the property test, the run-based dead-rule decisions, the dry replay and the 8-seed re-anchor with the owner ruling and provenance file.
- Risks: scorer files are 100-190 lines of hand rules, so the mechanical edit is wide (about 150 lookups, ten files); stateful rules read `context.pillar_event_counts` and keep that.
- Revert: each PR reverts alone; PR 2 restores PR 1's numbers (rows keep a `was:` comment until the re-anchor merges).
- SimQ coverage of these PRs: none on purpose, because they change how existing events are weighted and add no behaviour; the missing-row check is the coverage.
