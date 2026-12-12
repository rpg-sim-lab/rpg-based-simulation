---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
phase: done
date: 2026-12-09
tags: [cognition]
---

# Plan v2 (APPROVED with rulings; no code until the host slot and the worktree)

**v2: rulings applied (rpg-planner approval of v1, sha 4b0e60a0). Where this block conflicts with the text below, THIS BLOCK WINS; the body is v1 kept for the diff.**

1. Flag: a separate `OBS_REFLEX_TRACE`, default OFF in every mode (in no mode mapping, like `OBS_GOAL_CHOICE_TRACE`). Shared plumbing (core slot, one queue, one drain worker, Kernel start/stop). The writer checks its own flag per record type: `write_competition` needs `OBS_GOAL_CHOICE_TRACE`, `write_reflex` needs `OBS_REFLEX_TRACE`; the run-scoped writer exists when either is on. Reason: a record per brain decision is far more volume, so turning on goal-choice tracing must not pay it. Adds: `ObservabilityConfig.is_reflex_trace_enabled`, a flag test (default off in every mode, on by env / `set_flag_override`), config and contract lines. The queue's drop count is in `reflex_trace_summary.json`; a drop never changes state (tests: overflow the queue, state hash unchanged).
   Consequence for Decision 1: the Kernel's worker count (`_workers_started`) is unchanged only while one of the two flags is on; with both off there is no writer, as today.
2. Tests stay in `tests/unit/observability` and `tests/unit/engine` (plus the one integration test). No tests/architecture edits. If a guard belongs there I send rpg-planner the proposed test (candidate: the "every return site is preceded by `note_reflex` or allow-listed" source scan, and the "slot module / hook imports nothing from observability" pin; both written as drafts only).
3. Docs: NO new file in docs/observability. A "Reflex records" section goes into the existing `docs/observability/goal_choice_trace_contract.md` (flag, files, record, join rule, limits). `docs/guides/observability.md` gets one line.
4. `preempted_goal` = the kind AND the project id of the entity's current project (both null when none), documented as "what the body held"; no lookup of past competitions.
5. Slicing rule kept, plus: no ceiling raise of any kind; a new complexity row means the split into slices A and B, never a raise.
(a) `note_reflex` is a pure pass-through: no RNG, no clock, no state read beyond the values passed in, no mutation. Test: the state object (and the entity) is unchanged after the call (deep equality / identical canonical hash) with the writer present, absent, and failing.
(b) Step 1 (which executor the gate worlds use) is a code read, now in investigation_v2.md section 7, before any code.
(c) mechanisms.yaml: rpg-planner owns the content. I send the entries I would touch (list in investigation_v2.md section 8) and do not edit the file.
(d) Parity: the `strategic_cognition.yaml` row for the fixed order is `verified` with a limits note citing this ticket (not divergent: no behaviour changed). The trace-record row in `infrastructure.yaml` is `verified` with its test_path.
(e) The S9 digest-equality kit (a, b, c of the S9 section) goes to rpg-planner with its sha before any run, after S2a has the slot.

Scope = ticket items 2, 3, 4. Item 1 (the inventory) is `reflex_paths_v2.md`, stored with the ticket at close. No behaviour change: every edit to a decision site is a pass-through of the value that site already computed.

## Decision 1: which trace path (recommendation: the goal-choice trace's plumbing, a second record type in its own file)

Options:
- A. Put reflex lines into `goal_choice_trace.jsonl`. Rejected: that file is "one line per competition" with schema_version 1 and a published contract; a second line shape breaks readers that assume every line is a competition.
- B. `decision_trace_writer`. Rejected: it writes adventure route options inside one goal kind, wired from `AdventureGoalScorer.score()`; its record shape and index sidecar do not fit.
- C (chosen). Reuse the goal-choice trace's plumbing (run-scoped core slot, Kernel start/stop, bounded queue and drain worker, the flag `OBS_GOAL_CHOICE_TRACE`) and add `write_reflex(...)` to `GoalChoiceTraceWriter`, which enqueues a typed `ReflexRecord` line routed to a second file `reflex_trace.jsonl` (+ `reflex_trace_summary.json`). Why: same lifecycle and same off-cost (one global read), no new worker (so `_workers_started` and its pinned tests are untouched), reader joins reflex and competition by `(tick, entity_id)`, and the existing contract doc gets a sibling. Cost: a flag named for goal choices now also switches reflexes on; the contract says so.
Open for the planner: a separate flag `OBS_REFLEX_TRACE` instead (needs config.py + contract + a flag test). I prefer one flag for now.

## Decision 2: typed ids and records

- `src/core/reflex_id.py` (new, dependency-free like the slot): `class ReflexId(str, Enum)` with one member per inventory row that sets an action outside scoring. Initial members (names match the stored `reason` where one exists): COLLAPSE, GOAL_HYSTERESIS_HOLD, PANIC_RETREAT, LOW_HP_RETREAT, LEASH_RETURN, SAFETY_PRESSURE_RETREAT, FLEE_THREAT, KEEP_DISTANCE, REST_IN_PLACE, EAT_CARRIED, EAT_AT_CORPSE, NEED_FIRST_OBJECTIVE, NEED_FIRST_WAIT, OBJECTIVE_STEP, CONTRACT_OBLIGATION_GUARD, REGROUP, STALEMATE_BREAK, KEEP_WALKING, WATCH_HOSTILE, AVOID_HOSTILE, AVOID_NO_ROUTE, SEEK_COVER, BRACKETING, GUARDING_ALLY, INTERCEPTING, HOLD_CHOKEPOINT, KITING, PURSUIT_BLOCKED_KITE, ATTACK_ENGAGE, SKILL_ENGAGE, HOLD_BETWEEN_BLOWS, PURSUIT, FLIGHT_WITHHELD_FELT_LETHAL (R24's override). LOW_HP_RETREAT is separate from PANIC_RETREAT although both store reason PANIC_RETREAT (R15 vs R03). A `ReflexClass` enum (SURVIVAL_OVERRIDE, FLIGHT, GROUP_DUTY, COMBAT_POSITIONING, COMBAT_ENGAGE, OBJECTIVE_STEP) groups them for readers. A test pins that every inventory row has an id and every id has a row (the inventory is the source; a missing path fails the test).
- `ReflexInput(name, value, threshold, op)`: frozen; `name` from a per-id fixed tuple (e.g. REST_IN_PLACE: sleep_debt >= 20.0, in_danger False; PANIC_RETREAT: panic > 0.4, present_threat_terms, hunger/sleep_debt vs line). Values are the numbers the gate used, read from the same locals; no recomputation.
- `ReflexRecord(schema_version, tick, entity_id, reflex, reflex_class, inputs, preempted_goal)`; `preempted_goal` = the kind of the entity's current project (a typed read of `entity.strategic.current_project_id`) or null; it is "what the body held", not the result of a new competition (none is run). Documented as such.

## Decision 3: where records are emitted

Inline at the return sites, through one engine helper `note_reflex(state, entity, reflex_id, inputs)` in a new module `src/engine/tactical_reflex.py` that reads `get_active_goal_choice_writer()` (core slot) and, if present, calls `writer.write_reflex`. With the flag off the whole cost is one global read. The helper returns nothing and takes already-computed values.
Why inline and not a post-hoc map in `execute_brain` from `payload["reason"]`: the reason string cannot give the gate inputs (they would be recomputed: a second copy of each gate), is shared by two reflexes (PANIC_RETREAT), and is absent for collapse, hysteresis, objective steps, attack and pursuit.
Sites in helper modules (tactical_rest, tactical_avoid, tactical_hold, tactical_flight_guard, building_arrival) emit from where the builder knows its gate values, so tactical.py gains one-line calls rather than new branches (code-health: no new complexipy row, no ceiling raise; checked with the code-health gate before the S10).

## Decision 4: slices

All ids are in the enum from the start (the inventory must be complete), and all emitters land in this one change if the code-health gate is clean; if `evaluate_entity_intent` would gain a complexipy row, split: slice A (survival and flight: R01-R08, R24) first, slice B (group duty, combat ladder, objective steps) in a second PR. I will report after the first measurement.

## Decision 5: documents and ledger

- Inventory table stored with the ticket: `agent-working/stored_artifacts/<ticket>/reflex_paths_inventory.md` (v2 plus the close re-run).
- Bible 04: a "Reflex paths (limits)" subsection citing the ticket and linking the stored table: fixed order, constants are code, same for every kind unless a property gates, traced under the flag.
- `docs/observability/reflex_trace_contract.md` (new, next to the goal-choice contract); `docs/guides/observability.md` one line. Note: docs/observability is a five-file area in the role card; a sixth file needs the planner's ack.
- Parity ledger: rows in `infrastructure.yaml` for the reflex trace record (status verified, test_path set), and one in `strategic_cognition.yaml` for the fixed order as a documented limit (status per planner: `divergent`/`verified`).
- No divergence entry: no behaviour changes. The code and its S9 wait for the host slot after S2a.

## Order of work (after approval and the worktree)

1. Confirm the executor the gate worlds use (process pool or not) and write the limit into the contract.
2. Core: `reflex_id.py`; slot untouched.
3. Observability: `reflex_trace.py` (record + builder), writer `write_reflex` + routing + summary; kernel summary close unchanged.
4. Engine: `tactical_reflex.py`; wire the sites, one id at a time, each with its test.
5. Docs, ledger, mechanism note if mechanisms.yaml cites the tactical order (planner owns content; ask).
6. Gates: ruff, mypy (summary-out), code-health, tests per test_plan.md.
7. S9 digest-equality run (below).

## S9 digest-equality run (needs rpg-planner's S9 record and host slot)

Same seed, same world, gate worlds (crowded_frontier and frontier_living_world, seed 42, the lengths the gate uses): (a) trace flag OFF on the branch head vs OFF on origin/main at the same base: final state hash and proof digest equal; (b) flag ON vs OFF on the head: per-tick `CanonicalStateHasher` hash equal; (c) with the flag ON: records written / dropped from the summary, count per ReflexId, and a spot check that every id seen is in the enum. The script, its sha and its rc go to the planner before the run; "HOST JOB ENDED" right after.

## Out of scope (kept from the ticket)

Changing a reflex, its order or constants; moving constants to data; touching a pinned fixture (the trace is off by default, so none should change; if one does, it is an owner ask).

## Questions for rpg-planner

1. One flag or a new `OBS_REFLEX_TRACE`?
2. Guard tests in tests/architecture are testing-planner's area: ask them, or keep the analogous pins in tests/unit/observability?
3. A sixth file in docs/observability: ack?
4. `preempted_goal` = current project kind: enough, or should the trace also carry the last competition winner for the entity (a lookup of the previous goal-choice record, not a new competition)?
5. Slicing rule (Decision 4) OK?

## v2.1: later rulings (rpg-planner, after plan_v2 9e3bc780)

- Contract and Bible 04 note: the file order of `reflex_trace.jsonl` is not guaranteed under a worker pool; every join (with the goal-choice trace or the replay) sorts by `(tick, entity_id, reflex)`.
- mechanisms.yaml, `tactical_decision`, edited by me in the code change, worded as ruled: (1) `implemented_by` + `src/engine/tactical_rest.py::in_place_survival_update`, `src/engine/tactical_avoid.py::avoid_what_can_eat_me`, `src/engine/tactical_hold.py::leash_return_update`, `src/engine/sleep_debt.py::collapse_update`, `src/engine/building_arrival.py::building_arrival_update`, `src/engine/tactical_reflex.py::note_reflex`, `src/core/reflex_id.py::ReflexId`, `src/observability/cognition/reflex_trace.py::build_reflex_record`; (2) summary sentence: "The tactical pass runs a fixed reflex order before the goal path (inventory: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED); each reflex firing is traced under OBS_REFLEX_TRACE."; (3) NO re-stamp of `verified`; (4) regenerate `docs/brainstorm/mechanism_verification_view.md` (and the other R0 views) at close.
- Guard drafts stay in tests/unit/engine: the return-site scan is a completeness test of this ticket; layering is already enforced by the import contracts, so a contract line is added only if one is missing (check `.importlinter`/contracts for engine -> observability first). No routing to testing-planner.

## v2.3: implementation decisions (written during the code step, rpg-planner accepted 2026-12-09)

- **One record per flight decision, after the free-swing guard.** `flight_weighs_free_swing(state, entity, update, site, reflex=None, inputs=())` records exactly once: the flight's own reflex with the caller's gate inputs when the flight stands, or `FLIGHT_WITHHELD_FELT_LETHAL` (inputs: `proposed_flight`, `flight_site`, `felt_lethal_attacker_id`) when it was overridden. No record is written for a flight that did not happen. The decision body moved into `_weigh_free_swing` (returns the update to take and the attacker id); behaviour is unchanged.
- **Typed reason lookup.** Where one builder emits several reflexes (`avoid_what_can_eat_me`: FLEE_THREAT / KEEP_DISTANCE; `notice_unengaged_hostile`: KEEP_WALKING / WATCH_HOSTILE / AVOID_NO_ROUTE / AVOID_HOSTILE) the caller names the reflex from the stored reason through `REASON_TO_REFLEX` (`src/engine/tactical_reflex.py`). A test scans the builders' reasons and fails when one is missing from the table; production falls back to the caller's default instead of raising.
- **OBJECTIVE_STEP / NEED_FIRST_OBJECTIVE** are noted at the two callers of `pursue_objective` in `tactical.py` (its only callers); `building_arrival_update`, `tactical_objective` arrivals and `eat_at_hunger_corpse` run inside it and are covered there, with no edit to those modules. `building_arrival_update` therefore stays out of the mechanism's implemented_by list (it is reached through `pursue_objective`).
- `note_reflex(state, entity, reflex, inputs, update)` returns `update` unchanged (generic pass-through); inputs are plain `(name, value, threshold, op)` tuples built at the site; the writer converts them.
- Record routing: one queue and one drain worker; each record carries a stream marker; `goal_enabled` / `reflex_enabled` are resolved once by `start_goal_choice_trace` from the two flags. `goal_choice_trace_summary.json` counts `records_dropped` net of reflex drops (the queue is shared).
- Lint pre-check kit: `reflex_lint_v1.sh` (sha a2e3df24...); ruff in the shared venv is 0.17.0, not CI evidence.
