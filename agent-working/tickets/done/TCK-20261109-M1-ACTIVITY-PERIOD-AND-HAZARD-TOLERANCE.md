---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE

## Title
Each kind has an activity period, and each body has a hazard tolerance

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "An activity period per kind, and hazard tolerance per body."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Declare the activity period per kind and the hazard tolerance per body in content.
2. Wire their readers.
3. **Shape of the activity period (owner, 2026-12-12, #1093 7651559173):** day and night are a factor on scores. The kinds' active periods (SURV-08, Q5(a), 2026-11-17) become per-kind numbers in data, read by one shared formula that replaces the flat +30 night sleep bias (src/ai/goals/scorers.py). No day/night branch and no branch per kind or period in decision logic. rpg-designer shapes the formula so that the cognition milestone's scored proposals can reuse it (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA).
4. **Prediction sheet before any code (owner, 2026-12-12, #1093 7651596373), for sleep, food and time of day, all kinds:** one table of the numbers (need growth, action costs and recoveries from current data, plus the proposed per-kind factors); per species the expected action chain over at least one full day, with rough ticks and crossover points; the standard scenes (calm day, hungry at night, wounded with an idle enemy in view, attacked while starving, knows no food); the paper checks (nobody starves in the calm case, no flip-flopping near a crossover, species differ visibly, time is left for goals beyond survival); and what paper cannot show. The owner sees it before code starts. The full sheet for all goals belongs to the cognition milestone.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- (Split 2026-12-12: hazard tolerance moved to TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE; what follows applies here to the activity period and the sleep fixes only.)
- Both are declared in content and read by decisions, with no name branch and no day/night branch: changing a kind's period is a data change only.
- A run compares each species' actual timeline with the prediction sheet, and the differences are explained.
- A test pins one kind active by night and one by day.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA (reuses the formula)
- TCK-20261123-AN-EXHAUSTED-BODY-WITH-NO-BED-SLEEPS-ONLY-BY-COLLAPSE (lands together with the factor: without it the factor hardly reaches bodies that have no payable bed, and alone it would widen TCK-20261030)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE/

## Related Code Areas
content schemas, src/strategy/, hazard handling

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Durable state, lifecycle and clocks
No new persisted state type: the records are the existing tasks, projects and objectives (`rest_here` is a new objective target string, `REST_HERE_TARGET_ID`). Clocks: time of day from the world tick; the interruption check every 10 ticks, a hit the next tick; a sleep ends below a debt of 5 and a new one starts from 20.

## Implementation Notes
- 2026-12-12: prediction sheet by rpg-designer, with the owner: `day_night_factor_design.md` (sha256 70b72d9b), tables 3174d128, calculator b35325e9, in the main checkout's `.claude/handover/drafts/rpg-designer-day-night-factor/`; move them into this ticket's staging artifacts when work starts. Its main finding: the factor, the rest-on-the-spot fix (TCK-20261123) and sleep's own wake and urgency numbers must land TOGETHER. The fix alone would widen TCK-20261030-SLEEP-WINS-OVER-STARVING-HUNGER-WHEN-NO-BED. Owner answers (2026-12-12, #1093 7652019492): sleep until debt 5 with the urgent rise at 83-98; other goals at 0.2 in deepest rest; strength 1.0 for every kind first; and the day kinds' sleep hours are fixed on paper BEFORE code (mostly late evening and night, no midnight work shift on a calm day). If the recalculated sheet passes the same checks with these values unchanged, the code plan follows without a new owner yes; a changed value goes back to him. The first run compares real days with the sheet (its section 10 signals), including deaths while asleep.
- 2026-12-12: sheet v2 (59391333): peaks 15 (day kinds) and 3 (night kinds), approved values unchanged, checks pass. File-by-file change list for the plan: `code_change_list.md` (d53cfe6e), same folder. Owner (2026-12-12, #1093 7652092887): being hit WAKES a sleeper, every kind, in this change, in its own commit so it can be reverted and measured apart. Shape (owner, relayed by the lead the same day): not "if hit and asleep, then wake", but ONE general interruption rule driven by numbers in data: a stimulus has a strength, the held action has a hold strength, and when the stimulus beats the hold the body decides again; the rule never says what it does next. M1 scope: sleepers only, two stimuli (a hit, from `last_hit_tick` and `last_hit_attackers`; and hunger, with today's wake line of 57 expressed as numbers). A hostile merely in view is no stimulus. Today only pressing hunger wakes a sleeper (src/engine/scheduler.py `_is_need_woken`). TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET is related. A collapse also lasts longer (about 930 ticks instead of 390).

**Test inputs moved, assertions unchanged (old -> new):**
- `test_sleep_debt_collapse.py` window 700 -> 1200 ticks (a collapse now sleeps down to 5).
- `test_lodging_no_bed_and_arrival.py` (lodger rest end) debt 59.95 -> 6.15.
- `test_rest_in_place.py` (nearly rested sleeper) target the far inn -> no place.
- `test_a_blow_wakes_a_sleeper_through_the_real_kernel.py` the attack is staged as the striker's task.
- `test_personality_goal_modifiers.py::test_life_stage_multipliers` debt 50 -> 80 (the +30 night addition is gone).
- `test_expanded_goals.py` two town-return tests debt 90 -> 10 (a body with no bed now chooses to rest at 90).
- `test_sleep_ledger.py` rested wake debt 10 -> 4, plus a row pinning that 10 is not rested.
- `test_starving_search.py` night search against sleep (rpg-designer accepted the new order, 2026-12-13): the wolf rows 20 (searches) and 90 (sleeps) become human 20 searches, 90 searches, 96 sleeps and wolf 97 searches, compared after the modifier chain.

**Review fix, the walk-or-rest line (rpg-planner, 2026-12-13):** `tactical_rest` compared with `ESCALATION_FULL` (0.85), where sleep's escalation now starts, so a sleep that won on its escalation always lay down in the open. It now uses `sleep_numbers().pull_full`. Inputs moved in `test_rest_in_place.py`, assertions unchanged: far inn debt 75 -> 89, near inn 84 -> 97.6, the tactical pass 80 -> 90, per-kind rates 76 -> 91, never-tires 76 -> 91. Added: a tired body walks to a bed it reaches before the collapse line; a blow gets a sleeper below 98 up (real kernel).

**Re-recorded fixture (rpg-planner ruling, 2026-12-13, intended change):** `event_extractor_characterization/kernel_runs.jsonl`, 125 of 400 rows, all in `lifecycle_full_coverage_world:42`. Commit c96e28e78 switches `rhythm_strength` on for twelve kinds, so at world time 52 an orc with peak hour 15 is in deepest rest: guild and region_stabilization score at 0.2 and recover (1.0) wins. Orc 29 goes 'guild' -> 'recover' at call 51; first event change at call 75.

**Known limit:** a starving body in its active hours does not choose sleep, it collapses. On main it collapsed too, because the bedless sleep goal had no target (both by reading, not run).

**Assertions changed (rpg-planner ruling 2026-12-13):** `test_service_admission` [ATOMIC-False] expects `rest_here` at the body's own tile, was no target; `test_project_capacity` expects a fatigue project at `rest_here`, was `town_return` (test renamed); the registry pins 414 -> 418 and 277 -> 281. Then `unbound_files` 281 -> 278 (rpg-planner ruling 2026-12-13): the review fixes cite `core/activity.py`, `content/activity_settings.py` and `engine/interruption.py` in `registries/mechanisms.yaml`; they are true bindings, so the count goes down, which is what the pin tracks.

- `test_activity.py` call shape `time_factor(..., Rhythm(...), ...)` and its import.

**Staged blow, a gap in coverage:** in the first run of `test_a_blow_wakes_a_sleeper_through_the_real_kernel.py` the wolf beside the collapsed human never landed a blow, and why it chose no attack is unknown. The test now stages the attack as the striker's task, so it no longer covers that choice.

**Night search and the day/night factor do not both scale one score (checked at the merge of main f2c89cdaf, by reading):** `search_night_utility_factor` (0.75, `data/content/perception/perception_settings.yaml` line 73, applied in `src/ai/goals/scorers.py` `_hunger_without_open_way`) scales only the need's addition of a night search; the day/night factor turns down only the base score (`score - escalation`), and hunger's multipliers are `{active: 1.0, rest: 1.0}` (`data/content/strategy/activity_settings.yaml` line 26).
- 2026-11-21 (rpg-designer finding, via rpg-planner; inspected by rpg-planner-ubuntu at e72270894 and 87792e3e8): no code at either sha declares a kind's active period. SURV-08's periods exist only as owner text (Q5(a)). The O3 trace (TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES) measures rule R5 against a kit-side copy of that table. An R5 miss there is tagged "SURV-08 law MISSING in code" and is evidence for this ticket either way.
None yet.

- 2026-12-14 (close): Each kind has a peak hour and a rhythm strength in data; time of day is a factor on goal scores; a sleep lasts until a debt of 5; a hit or hunger wakes a sleeper through one interruption rule with its numbers in data. Hazard tolerance is out of this ticket (TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE).

## Test Summary
check_v5 on 91f09c1e4: mypy 0; code health OK (2 new, 2 worse, report-only); import contracts 17 kept, 0 broken; 23 test files naming actions.py or touched: 228 passed, 1 xfail; access audit 78; architecture 273. check_v4 on 5c16f75fe: unit engine 2063, core 442, strategic 1122, tactical 124, ai 212, observability 1391 passed, scenarios 240, guards 549; four DuckDB / pattern-mining tests fail in the full chunk and pass alone on head and main.

## Files Changed
`src/core/activity.py`, `src/content/activity_settings.py`, `src/content/interruption_settings.py`, `src/engine/interruption.py`, `src/ai/score_modifiers.py`, `src/ai/goals/scorers.py`, `src/engine/sleep_debt.py`, `data/content/strategy/activity_settings.yaml`, `data/content/strategy/interruption_settings.yaml`, `data/content/living/species.yaml`; ch01, ch04, divergence 2.267, parity ledger, mechanism registry.

## Completion Summary
- Each kind has a peak hour and a rhythm strength in data; time of day is a factor on goal scores; a sleep lasts until a debt of 5; a hit or hunger wakes a sleeper through one interruption rule with its numbers in data. Hazard tolerance is out of this ticket (TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE).
- Gate-world run (day_night_v5, seeds 43-46, base f737a204d, head 5c16f75fe): human sleep inside the night window, days 5-7: frontier_living_world 40.7% -> 54.5%, urban_political 41.4% -> 51.1%; crowded_frontier days 3-4: 47.9% -> 62.1%. The 60% bar is NOT met in the two long worlds. Villages with no humans left: 1 of 12 -> 3 of 12 (TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT).
- Criterion "a run compares each species' actual timeline with the prediction sheet, differences explained": PARTLY met. The run compares each species' share of sleep in its window and its time by project; no hour-by-hour timeline comparison was made and the causes of the misses are not fully traced.
- Orcs stay day-active (peak 15) by owner decision (#1093 7684748214).
