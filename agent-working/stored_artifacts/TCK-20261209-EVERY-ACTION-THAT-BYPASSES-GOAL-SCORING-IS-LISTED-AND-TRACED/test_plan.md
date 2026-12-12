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

# Test plan (DRAFT; nothing run)

## Unit: one scene per ReflexId (tests/unit/observability/test_reflex_trace.py, plus tests/unit/engine/test_reflex_sites.py)

Method: build a small `AuthoritativeState` with the scene's bodies, set a fake in-memory writer into the core slot (`set_active_goal_choice_writer`), call `TacticalDecisionSystem.evaluate_entity_intent` directly (no Kernel), clear the slot in a fixture teardown. Assert (a) the returned update is the same as with the slot empty (no behaviour change), (b) exactly one reflex record with the expected `ReflexId`, (c) the record's inputs carry the named gate values (e.g. hunger 62 >= 40, threshold 40.0), (d) `preempted_goal` equals the current project kind or None.
Parametrised table (id, scene recipe, expected input names):
- COLLAPSE: sleep_debt 98; GOAL_HYSTERESIS_HOLD: project locked, held target in view; PANIC_RETREAT: hp 15%, hostile adjacent, destination exists; LOW_HP_RETREAT: engaged, hp 12%, panic gate false (high bravery) to isolate R15; LEASH_RETURN: leash_radius 10, 12 tiles from home; SAFETY_PRESSURE_RETREAT: need profile safety 0.9, present threat; FLEE_THREAT and KEEP_DISTANCE: predator THREATENING / WARY at 5; REST_IN_PLACE, EAT_CARRIED, EAT_AT_CORPSE: fatigue project / carried food hunger 62 / carcass in reach; NEED_FIRST_OBJECTIVE and NEED_FIRST_WAIT: pressing hunger with a non-acting hostile, need project vs non-need project; OBJECTIVE_STEP (walk, interact, building arrival: one scene each, one id with `sub` input); CONTRACT_OBLIGATION_GUARD, REGROUP, BRACKETING, GUARDING_ALLY: group fixtures (leader interacting, anchor 20 away, vanguard + ally targeting, protector with wounded leader); STALEMATE_BREAK: stale_ticks 11 not adjacent; KEEP_WALKING / WATCH_HOSTILE / AVOID_HOSTILE / AVOID_NO_ROUTE: adjacent unengaged hostile with `last_combat_posture` ignore / watch / avoid (route / no route); SEEK_COVER: skirmisher vs ranged hostile; INTERCEPTING; HOLD_CHOKEPOINT: vanguard on a chokepoint; KITING and PURSUIT_BLOCKED_KITE; ATTACK_ENGAGE, SKILL_ENGAGE, HOLD_BETWEEN_BLOWS (readiness 40, adjacent); PURSUIT; FLIGHT_WITHHELD_FELT_LETHAL: last hit share >= hp, engaged attacker.
Completeness tests:
- every row of the stored inventory has a ReflexId and every ReflexId has a row (reads the table's id column);
- every ReflexId has an input-name tuple and at least one test scene (parametrised ids == enum members);
- a source scan (like the architecture guard) that each `return` in `evaluate_entity_intent` and the helper builders that sets task or navigation is preceded by a `note_reflex` call or is listed in an explicit "no action" allow-list (catches a new bypass added later). Candidate for tests/architecture (testing-planner's area): question 2 of plan.md.

## Record shape and writer (tests/unit/observability)

- record dict is JSON-serialisable, keys sorted, floats rounded to 4 places, `schema_version` 1; unknown enum value rejected;
- `write_reflex` never raises into the caller (a builder error is logged), reaches no file I/O (same AST pin as the competition writer), uses no clock/random/uuid;
- routing: reflex items land in `reflex_trace.jsonl`, competitions in `goal_choice_trace.jsonl`, both from one worker; summary file counts written / dropped per file; the existing competition tests are unchanged.

## Hash neutrality (tests/integration/observability/test_reflex_trace_kernel.py)

Copy the shape of `test_goal_choice_trace_kernel.py`: same seed and ticks, trace on vs off, `CanonicalStateHasher.get_hash` equal every tick; flag off creates no writer and no `reflex_trace.jsonl`; the slot is empty after the run; two seeded runs give identical reflex lines. Plus one test with the flag ON through a scenario that fires at least three different ids, asserting each appears in the file.

## Gates before the S10 (affected test dirs, per the standing rule)

ruff; mypy (`--summary-out`, judge rc + summary); code-health gate (no new complexipy row on `evaluate_entity_intent` or the helpers; no ceiling raise); tests/unit/engine, tests/unit/observability, tests/unit/strategic, tests/architecture, tests/integration/observability, and every test that names a changed module (`git grep -l` the module names; an inventory of tactical.py importers); `tests/tools` untouched. Line citations in docs (`file:line`) re-checked with docs_search + grep after the edit.

## S9 digest-equality run

As in plan.md. Pass: OFF-vs-main final state hash and proof digest equal for both gate worlds; ON-vs-OFF per-tick hashes equal; summary shows dropped 0 (or the drop count is reported, not hidden); every id seen is in the enum. Evidence rows label what was inspected/executed.

## Not tested here

Process-pool runs (the slot is empty in a child process; documented limit); throughput impact (flag off costs one global read per reflex site; a measurement is a flag, not a gate, per the no-optimisation rule).

## v2 additions (rulings applied; v1 text above kept)

- **Flag test** (tests/unit/observability): `OBS_REFLEX_TRACE` is off in every observability mode, in no mode mapping, on only by env (`OBS_`/`SIM_`/`RPG_` prefix) or `set_flag_override`; `OBS_GOAL_CHOICE_TRACE` on alone writes no reflex line; `OBS_REFLEX_TRACE` on alone writes no competition line; both on write both files from one worker.
- **Drop never changes state**: fill the bounded queue past its size with the reflex flag on; assert the drop count in `reflex_trace_summary.json` and that the entity/state canonical hash equals the run with the flag off.
- **note_reflex is pure** (tests/unit/engine): call it with the writer present, absent and raising; assert the state and entity objects are unchanged (same `CanonicalStateHasher` hash and field equality before/after), no RNG draw (the DeterministicRNG call counter unchanged) and no exception reaches the caller.
- **Worker-packet path**: call `evaluate_entity_intent` through `default_simulation_worker` with a `WorkerPacket` state and assert a record is written (the helper reads only `.tick`).
- **Determinism wording**: the two-seeded-runs test uses `max_worker_count = 0` (or compares lines sorted by (tick, entity_id, reflex)); the contract states the file order is not guaranteed under a worker pool.
- **Preempted goal**: record carries `preempted_goal = {kind, project_id}` or null for a body with no current project; tested with both.
- **Docs tests**: the "Reflex records" section exists in the goal-choice contract doc and names every ReflexId (a test parses the enum and the section, so a new id without documentation fails); the docs `file:line` citations re-checked.
- **Ledger**: `strategic_cognition.yaml` fixed-order row `verified` with the limits note citing the ticket; `infrastructure.yaml` trace-record row `verified` with its test_path (P0 rows need a passing test_path).
- **Gates**: no ceiling raise of any kind; a new complexity row means the A/B split.
- **S9 kit**: the digest-equality script and its sha go to rpg-planner before any run.
