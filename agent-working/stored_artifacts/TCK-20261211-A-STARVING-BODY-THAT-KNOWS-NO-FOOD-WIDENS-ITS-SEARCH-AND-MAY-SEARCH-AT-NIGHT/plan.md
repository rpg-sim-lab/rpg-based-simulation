---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
tags: []
---

# plan: a starving body that knows no food widens its search and may search at night

Status: PLAN ONLY, no code. Written from reads of main 32d19a475 (inspected; nothing executed).

## 0. Item 3: why max hunger never kills. BY DESIGN
- `src/engine/starvation.py` line 28: `death_ticks: int = 6000` ("ticks from the starving line to death for a full-health body"). Line 51-53: `hp_loss_period(max_hp) = max(1, round(death_ticks / max_hp))`. Line 57-63: `hp_loss` is 1 HP once every period at hunger >= starving_line (95), staggered by entity id.
- Orc 37, max_hp 150: period = 6000/150 = 40 ticks. Hunger passed 95 near tick 1900 (stuck at 100 from ~1900). Over 3100 ticks that is 3100/40 = 77.5 HP lost; the measured 150 -> 73 is 77. The numbers match with no other drain, so the starvation path is reached and works at the designed rate.
- Death comes ~6000 ticks after the line, i.e. tick ~7900 for these orcs; the S2b-i run ended at 5000. So no death was due. By design; no defect, no fix. (Bible 01 biological pressures; the rate is a data-like table in starvation.py, not touched here.)
- Consequence for the proof: a 5000-tick world shows no starvation death from a body that crossed the line after tick ~0 unless it starts hungry; the proof counts "acts visibly on hunger", plus any starvation deaths that do occur, named with cause. A run past tick 8000 is NOT proposed (cost); the hp curve is the signal.

## 1. Widening search
Today (`search_cells.area_tiers`): an unhomed body has tiers ring 0..`search_region_rings_max` (data: 1) of regions (ring = regions within `search_ring_gap_tiles` 10 of the previous ring); a homed body has its leash box and, only at pressing hunger (>= 0.6 x 95), one extra ring tier. Once those cells are swept the step closes SEARCHED_OUT, which is the orcs' hold. Rule 0 (a known settlement place, walked to first) already precedes every cell, so "known settlements first" is existing behaviour; widening only adds farther tiers AFTER them.
Design (no body flag, no region-type knowledge needed):
- `extra_rings(hunger) = 0` below `search_widen_hunger_onset`; else `min(search_widen_rings_cap, 1 + floor((hunger - onset) / search_widen_hunger_step))`. Total rings = `search_region_rings_max + extra_rings`. Applies to both homed (tier appended per ring) and unhomed bodies, so a homed body in famine is no longer capped at 1 extra ring.
- data/ keys (perception_settings.yaml + schema.py + perception_settings.py, all required, load-checked): `search_widen_hunger_onset` (default = the pressing line, 57), `search_widen_hunger_step` (10 hunger per ring), `search_widen_rings_cap` (4). Defaults are unmeasured guesses, to be set against the region-size read in step A below.
- Near before far: tiers stay nearest-ring-first and cells nearest-Manhattan-first inside a tier (existing). Marks stay world-anchored, so widening as hunger rises never re-sweeps swept cells; forgotten cells (2400 ticks) are re-searched.
- "Toward forests, roads, towns" (the ticket's open question): NO region tags are needed and none are used. Rings follow region adjacency (geometry); a ring that crosses a forest or a road is searched because it is adjacent. A body bias by region type would need the body to KNOW region types (S3 told leads / known regions), so it is deferred and recorded in the ticket notes as a decision, not built. Owner can overrule.
- Durable state: none new. Rings are derived each read from hunger (read-only, no RNG); marks are the existing `SpatialMemory.swept_cells`. Cost: a ring walk is O(regions) per call; perf flag only (owner 11-30).
- Variety: from each body's hunger, start/home region, senses (what a mark proves) and its own mark history; no per-kind list.

## 2. The night choice at 95+
Today: `known_places.search_probe` returns TOO_DARK when a searchable class passes by day but fails at night; `opening_steps._search_step` closes SEARCH with reason TOO_DARK; `scorers._hunger_without_open_way` maps it to NeedAccess.TOO_DARK and the body holds.
Design (a scored choice, not a switch):
- In `search_probe`, when the body is at or past `search_night_hunger_line` (data, default = the starving line 95 read from `src.core.need_lines`, one source), a night probe tests each searchable class at a REDUCED reach `search_night_reach_tiles` (data, default ~4) with the night flag on, instead of `side + mark`. Pass: the step opens, flagged `night_search=True`. Fail (no sense reaches even that, e.g. a vision-only body in dead dark): stays TOO_DARK. Below the line: unchanged TOO_DARK.
- The choice is scored where the goals are scored: `scorers._hunger_without_open_way` multiplies the hunger pull of a night-search step by `search_night_utility_factor` (data, default 0.6, < 1). The brain then takes the hunger goal over rest/sleep (FATIGUE, SleepScorer) only when its escalated pull still beats them; a body with high sleep debt rests, a ravenous rested body searches. This keeps "every action from the brain" (no fixed reflex).
- Night marks (the sweep must not claim what the reduced sight could not prove): a mark written under a night search expires after `search_night_mark_forget_ticks` (data, default 300) instead of 2400, by writing the tick backdated by (forget - night forget). No new field; `is_swept` is unchanged. Cells walked at night are re-looked by day soon; places the body perceives at night still enter `known_places` (the perceive pass already takes the night flag).
- Docs: Bible 04 section 5 (search closes TOO_DARK ... "reopens at dawn or night vision or smell") gets a sentence: at hunger >= the night line it reopens at a reduced reach with a scored cost; parity row (strategic_cognition.yaml, S2a rows ~l.4880) text and `evidence` updated; intentional_divergences 2.265 amended; registries/mechanisms.yaml `known_places` entry text (implemented_by unchanged unless a new function name lands).
- Open for the planner: whether the default night reach/factor are acceptable pins; they are unmeasured guesses and live in data (not test pins), measured in the proof. Any pinned test number that moves goes to the owner via you (rule).

## 3. Overlap with TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE
Same code: `known_places._class_perceived` / `search_probe` / marks pass, `search_cells`. Its probe-distance fix (Chebyshev reach vs Manhattan falloff) changes what is searchable and what a mark proves; my night probe and night marks are built on that same call.
Proposal: the PROBE ticket lands FIRST (smaller, three failing-first fixes, and it gives a correct baseline so this ticket's before/after is not mixed with probe-correction digest moves); this branch then merges main (never rebase) before any code, and the night probe is written on the corrected distance semantic. If the probe ticket stalls, fallback: this one lands first and the probe ticket merges main; the cost is two digest moves read together. Your ruling.

## 4. The proof (after code; each run needs your slot + an S9)
Order: unit tests (touched dirs: tests/unit/engine, tests/unit/ai, perception content, mechanic_scenarios, tests/architecture) + mypy gate FIRST in a clean archive with no PYTHONPATH + code-health gate; then the three S2b-i gate worlds (crowded_frontier s42 and the two others of s2b_measure_v3), base = 32d19a475 (or main after the probe ticket) vs head, one frozen archive per arm.
Read, base vs head:
1. Orcs 34/37/38: position trace, goal per tick, hunger, hp, SEARCH vs TOO_DARK vs SEARCHED_OUT counts; pass = they find food, or roam out of the 164-200/60-100 box, or search at night (visible action on hunger), not sitting at 100 through nights.
2. TOO_DARK >= 95 count (crowded 5700 ticks) falls; TOO_DARK < 95 unchanged.
3. Starvation deaths per world, each named (id, kind, tick, hp path), base vs head; per-day hunger rows (the 11-19 rule); a body choosing night search over sleep logged with its sleep debt (the trade-off is real).
4. F2 = 0; S2a rows (SLOW_SEARCH, STUCK = 0 hard bar, unexplained misses 0); digest moves named by cause.
Before the run: a small read-only region-size table (rings 1..4 area/regions per gate-world stronghold) to set the default cap; and the gate distance table at night for the orcs' kind (what passes at 4 tiles). Both need an S9 note.
Reporting: results go to you before the next stage ask.

## 5. SimQ coverage
None sees this change, on purpose: no `src/simulation_quality` or `config/simulation_quality` file references SEARCH, TOO_DARK, SEARCHED_OUT or starvation/hunger (grep of both trees, 0 hits). What sees it: the S2a search observer rows (tests/helpers/search_observer.py), the gate-world hunger rows and F2 in the proof. A SimQ pillar for "bodies at max hunger act" would be a new pillar, not this ticket's scope; I record that as a follow-up suggestion, your call.

## 6. Tests (failing first)
Widening: extra_rings table vs hunger; cap; homed and unhomed; swept marks persist across a ring growth; rule 0 still first. Night: probe passes at reduced reach at/above the line and stays TOO_DARK below; the score factor makes sleep beat a night search at high sleep debt and lose at low; night marks expire at the short life; typed settings load refuses bad values. Architecture: probe/steps stay read-only (no state write), no RNG.

## 7. Decisions recorded for the ticket notes
Item 3 by design; no region-type bias (deferred, S3); night choice scored in scorers via a utility factor, probe at reduced reach; night marks short-lived; no new durable state; defaults are unmeasured, in data; probe ticket first (proposed).

(Written before any code; to be updated if the reads in section 4 change a default.)
