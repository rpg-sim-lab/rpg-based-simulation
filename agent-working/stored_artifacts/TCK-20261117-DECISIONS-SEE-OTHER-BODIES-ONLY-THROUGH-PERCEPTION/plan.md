---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
artifact_type: plan
tags: []
---

# Plan: decisions see other bodies only through perception (PERC-02b)

Plan phase only; no code until rpg-planner has read it and the designer has defined the own-job. Rows (D1-D29, A1-A10, K1-K5) are in investigation.md.

## 1. The query
`perceived_neighbours(subject, state, radius=10.0, *, max_targets=5) -> List[EntityState]` in a new `src/engine/perceived_neighbours.py` (see the import note). Order: radius pre-filter (`get_neighbor_view`, which already returns [] for a lodger) -> sense gate (`appraisal.perceives`: alive, not lodged, gate, error = not perceived) -> saliency top-k (`SensoryFilter.filter_saliency`). Each site keeps its current radius and its current k.
- Night comes from `is_night(state.world_time)`, tick from `state.tick`: the query takes `state` so no caller passes them.
- **Home settled statically (2026-11-27, codebase/structure/importlinter.toml):** the layers contract puts `src.world` in the simulation-systems layer ABOVE `src.engine`, so world -> engine is allowed; engine -> world is upward and exists only as pinned `ignore_imports` (e.g. `src.engine.behavior_consumers -> src.world.perception.gate`). Callers of the query sit in src/engine (D4, D5, D6, D12, hostility), so a query in src/world would need new upward ignore entries (growth in the baseline, which the rules forbid shaping to a gate). **Decision: the function lives in `src/engine/perceived_neighbours.py`, beside `appraisal.perceives`** (engine callers import it flat, ai/systems/observability import downward, domains/strategy callers already import engine.spatial_query under existing ignores). The ticket's code-area `src/world/perception/` keeps the gate only. Verify with `structure.import_contracts ci` at code time (needs a slot).
- `perceives` is not duplicated: `perceived_neighbours` calls it.

## 2. Moves (in order, one commit per group)
1. Query + unit tests (no site moved).
2. Shared helper and scorers: D3 `perceived_hostiles`, D1, D2, D4, D5, D6, D12 (`perceived_threats` takes the already-perceived list), D29 (ledger sampler follows D3).
3. Intelligence and salience: D13-D17, D19 (hunt keeps `relation()`; swaps `nearby_entities` for the query), D22, D24, D25 (radius part), D18 (drop the whole-world scan; K3).
4. Held target: D20, D21 (hold ends when the target is no longer perceived; the objective keeps its last-seen position rather than the true one). This is the riskiest behaviour move: a chase already ends at the edge of perception through `_held_target_in_view`, so the objective hold is brought to the same rule.
5. Observable intent (P4): D9 `_coming_for(other, entity, tick)` = `other` closed the distance on its last step (typed `last_position`) OR `attacked_me_recently(other, entity, tick)` (typed hit record, the existing hit window `ATTACKED_RECENTLY_WINDOW_TICKS`). The task-payload read goes. `appraise` passes its tick.
6. Rows 7/8 (planner: in scope): D7 `_task_acts_on` and D8 TARGETED: acts-on = hit within the window OR (typed movement_mode in PURSUIT_MODES and the distance closed). The attack-by-task branch goes; the hit record already covers an act that landed. D10/D11 `combat_engaged`: from the typed hit record both ways plus the subject's own task only. These change SURV-07 row 88 and CONFLICT semantics: **gate: rpg-planner rules D7-D11 before code** (K1); if not ruled, 3b ships D9 only and D7/D8/D10/D11 are recorded as limits with the ticket cited.
7. Allowlist test (P1) and the P4 tests; docs: Bible ch04 (perception), world rule PERC-02 note, divergence 2.211, parity STRAT-353, known_limitations; K2/K4/K5 rows in the limits.

## 2b. Rulings by rpg-planner (2026-11-27)
K3 yes (drop intelligence.py:235 scan). K4 deferred (witnesses unchanged, limits line). K5 allowlist with TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY, no move. K1/K2 and the own-job go to the designer; until K1 is ruled D7/D8 are IN scope and legality's relation context (D11) stays allowlisted as execution truth (D10 follows D11 until ruled).

## 3. Not moved here
A1-A10 (execution, legality, accounting, lifecycle, group channel); K2 corpses, K4 witnesses, K5 whole-world censuses (Item 4); stealth; weather.

## 4. Allowlist test (P1), shape
`tests/architecture/`-style static test (AST, no sim) in `tests/unit/engine/test_decisions_read_bodies_through_perception.py` (route: tests/architecture/** belongs to testing-planner, so the file goes under tests/unit and the routing is flagged). It walks the decision dirs (src/engine tactical*/appraisal/cognition/work_wake/hostility/domain/cognition, src/ai, src/systems/strategic_systems, src/domains/{combat_engagement,cooperation}, src/strategy, src/observability/run_ledger) and fails on any call to `get_neighbor_view`, `nearby_entities`, or iteration/`.get` over `state.entities` unless the (file, function) pair is in an explicit ALLOWLIST dict, each entry carrying a reason and an item (A1-A10, K5). New entries need a reason string; the dict is the audit record. Count in the test = the P1 number (0 unlisted).

## 5. P4
Static: AST test that `_coming_for` (and `appraise`) read no `.task` attribute of `other`. Unit: other targets me but did not close and did not hit -> False; closed the distance -> True; hit me within the window -> True, outside -> False; no `last_position` and no hit -> False.

## 6. Risks / flags
- Behaviour shifts: a stationary attacker that targets but neither moves nor hits no longer reads as THREATENING/TARGETED; saliency top-k now picks among perceived bodies only (a body out of sense no longer takes a slot). Both show in the own-job as flee episodes and perceived hostiles (BALANCE, Phase 3, reported not gated).
- Perf: measured only (investigation.md); a slowdown is a FLAG.
- Kit: any measurement kit lives on `evidence/<scope>-kit`, never in the PR.
- Existing-test red: stop, report, edit nothing (a pinned expectation is rpg-planner's ruling).
