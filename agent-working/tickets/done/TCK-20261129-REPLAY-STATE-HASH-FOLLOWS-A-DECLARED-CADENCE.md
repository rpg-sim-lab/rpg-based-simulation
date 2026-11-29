---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
phase: done
date: 2026-11-29
tags: []
---

# TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE

## Title
The replay state hash follows a declared cadence: audit runs at tick 0, every 100 ticks and the end; live runs at the end only; every tick is a switch, off by default

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Owner decision #715 7251381014 (2026-11-29, verified by API; full text in the stored artifact). It amends PERF-D5 and dispatches this change to rpg-planner-ubuntu and rpg-implementer-ubuntu, with perf-planner drafting the PERF-D5 text. Lead readings: #715 7251403989. RPG M1 keeps priority.

Today `Kernel._phase_persistence` (src/engine/kernel.py:1112-1131 at 13a648fd0) takes the proof digest every tick when replay is allowed and (`audit_mode` or `replay_richness == "FULL"`). No code in src, tools, the frontends or .github reads the per-tick values; tests pin them.

## Scope
1. **Cadence, decided inside `CanonicalHashScheduler`** (src/engine/checkpoint.py, the one entry point of PERF-D5 point 3; the kernel asks it and holds no second copy of the rule; a skipped tick never calls `compute_digest`, and every computed replay digest keeps `reason="replay"`). With replay allowed:
   - switch ON: exactly today's condition and values, with the memo.
   - switch OFF, `audit_mode`: digest at `TICK_END` when `tick % 100 == 0` (`REPLAY_DIGEST_CADENCE_TICKS`, a named constant, from the tick number only), taken WITHOUT the memo.
   - switch OFF, not `audit_mode`: no per-tick digest at any tick.
   - The cadence follows `audit_mode` alone. A pinned governor, `signals_zeroed`, or `signal_contract=CANONICAL` without `audit_mode` is a live run.
2. **Statuses.** New `DigestStatus.NOT_COMPUTED_CADENCE = "not_computed_cadence"` for a tick the cadence skips. A tick that today's policy would not hash (no `audit_mode`, richness not FULL) keeps `NOT_COMPUTED_LIVE_POLICY`. `value` is null for both, never an earlier value. The `TICK_END` payload keeps its three keys.
3. **Tick 0.** A new replay event `RUN_START` (system `KERNEL`, tick 0, the same three payload keys) is emitted once, before the first tick's phases and outside every phase timer, when `audit_mode` is on, replay is allowed and `state.tick == 0`. A kernel started from a checkpoint (tick > 0) emits none, and neither does a live run. It is not a `TICK_END`, so anything that counts `TICK_END` per tick is unaffected. The digest is memo-free.
   - plan.md lists everything that reads the replay stream by event type or counts events (replay manager, buffer retention, the MINIMAL richness filter, warehouse adapters, replay fidelity and conformance tests), and shows for each that RUN_START is neither dropped nor breaks it.
4. **Switch: `RuntimeProfile.replay_digest_every_tick: bool = False`** (src/config/profiles.py). PERF-D5 point 4 asks for a declared profile field; a bool passes through `ConfigLoader`'s env loop (`RPG_REPLAY_DIGEST_EVERY_TICK`). There is no kernel flag.
   - Trap: `src/perf/benchmark_record.py::profile_hash` hashes `model_dump()`, and `identity.config.profile_hash` is a comparison key (benchmark_record.py:782) stored in tests/perf/baselines/*.json. A new field would move every profile hash, and the owner did not approve any baseline change. `profile_hash` must leave the field out when it is False (and only then), so every existing profile hash is unchanged. Test: the hashes of the four PROD profiles and of `make_perf_profile` equal the values computed at 13a648fd0 (pinned literals), and the switch set to True gives a different hash. perf-planner acked this (2026-11-29) if: only this named field is dropped and only when False (no general omit-defaults rule), with a comment citing this ticket and saying that code changes are tracked by `engine.commit`, not by this hash; and docs/performance/benchmark_identity_schema.md gets one line where profile_hash is described.
   - Leaving the field out would make replay-on records from before and after look comparable although they hash at different cadences (`engine.commit` is not a blocking key). So `collect_identity`, when the run has replay on (the same test `observer_level` uses), writes `replay_digest_every_tick` = the profile's value into the record's COPY of `identity.config.flags` (a blocking key, benchmark_record.py:783), never into the kernel's flags; replay-off records are unchanged (perf-planner's condition, 2026-11-29). Tests: replay-on identity carries the key; replay-off identity is unchanged; a replay-on record without the key against one with it is a mismatch on `identity.config.flags`. One sentence on the same line of benchmark_identity_schema.md. All nine tracked records with a profile_hash are no_replay=true (checked by rpg-planner-ubuntu at 13a648fd0), so no stored record changes. Update `profile_hash`'s docstring, which says any behaviour-changing field changes the hash.
5. **Memo.** The #1013 `CanonicalFragmentMemo` and `raise_if_stale` run only with the switch on. Nothing is deleted.
6. **Unchanged.** Events, decision traces, `REFINED_UPDATE`, `_guard_stability` / `_guard_gross_isolation`, the shutdown digest (`ShutdownResult.final_hash`, manifest `state_hash`), the certification harness, digest values, the scheme and all baselines. Replay off: nothing is added.
7. **Docs in the same PR** (grep again on the branch; this list may be incomplete):
   - docs/engine: deterministic_execution.md ("When it is computed", the memo paragraph, the payload schema note, the "Not built" line, "Per-tick digest comparison", and the test_determinism_suite.py line: it compares FINAL hashes of ten runs, not per-tick digests; also its `tick_hash sequence` line under Checkpoint files), kernel.md Phase 7, known_limitations.md 2.4 including the memo limit at :154, contracts/ that mention the trail (grep), state_update_compaction.md:100 (check only: it says metrics appear in `TICK_END`).
   - Parity ledger infrastructure.yaml: INFRA-223 (its text still says "SKIPPED"), INFRA-363 (check), INFRA-424, and the #1013 entry if one exists. Regenerate views.
   - docs/architecture: lead's ADR text, applied exactly from main checkout .claude/handover/drafts/lead-planner-hash-cadence-adr-text.md (sha256 49f1f40e3e20fa8a834a80c3502b64dfa4627ecca12d953dc45b9b129557b83e). perf's PERF-D5 commits c34845086, 8012a9717 and 10480b7ca, taken with this ticket id; perf sends the approval and built wording at PR time.
   - docs/plans/architecture trail wording: conformance_suite_design.md, distributed_workers_experiment_design.md, next_generation_engine_feasibility_review.md, engine_execution_modes_proposal.md. These are architecture-planner's (route.py), and that seat does not run on this host. Do NOT edit them: list every line, marking which still require the full trail (known: conformance_suite_design.md Mode 1 and 3 assertions; distributed_workers_experiment_design.md :168, :371, :515) and which are descriptive. lead-planner puts the route to the owner before the push ask, because the owner's condition is "every affected doc" in this PR.
   - docs/performance: hash_callsite_inventory.{md,json} (`tools/perf/hash_callsite_inventory.py --check`; regenerate), optimization/baseline ledgers only if they state the cadence (perf's lane, ack first). Acked: the `contract_kernel_args` docstring in tools/perf/_profiling_common.py (replay=True no longer means a phase-7 digest every tick). Do not set the switch in tools/perf/profile_engine.py or the long-run harness. Ask perf if tests/perf or tests/unit/perf break.
   - docs/guidelines/intentional_divergences.md: one entry in block 2.250-2.299 only if a Bible or contract statement is changed in behaviour; otherwise say in the PR why none.
   - Docstrings: `CanonicalHashScheduler`, `CanonicalFragmentMemo`, `not_computed_by_policy`, the CANONICAL_MEMO_AUDIT_PERIOD comment, EntityState.to_canonical_dict ("per-tick replay digest only").
8. **PR text** states that outside audit mode, faster ticks can change when the governor lowers the runtime mode, so ordinary runs can differ from before.

## Out of Scope
- Deleting the memo or its audit. Any change to a digest value, the scheme, PERF-D2, CLAUDE.md's determinism rule, or item e of the proposal.
- Cadence hashes when replay is off; a replay record of the shutdown digest.
- perf's saving measurement (perf's own GO). `no_replay` for paired arms (TCK-20261023-PAIRED-ARMS-RUN-WITHOUT-THE-PER-TICK-REPLAY-DIGEST).
- Any edit to sealed run dirs or to the sealed replay-digest kit's evidence.

## Acceptance Criteria
1. Switch off, audit: over a real-world run of at least 201 ticks, `RUN_START` (tick 0) and exactly ticks 100 and 200 carry a computed digest equal to a fresh memo-free `get_hash` (and to `canonical_reference`); every other `TICK_END` has null and `not_computed_cadence`; the memo stays empty. `RUN_START` is read back from the written chunk, not only from a spied emit.
2. Switch off, live: no digest is computed in `tick_once` (spy on `get_hash`), no `RUN_START`; NORMAL gives `not_computed_cadence`, DEGRADED `not_computed_live_policy`, SURVIVAL no event.
3. Switch on: the per-tick hash at every tick equals the pre-change value (base tree 13a648fd0 or the branch's merge base) on 2 real worlds; memo and audit behave as the #1013 tests require.
4. Final hash equal: base against new, and switch off against on, on 2 real worlds. This matters because about 22 state classes cache their canonical dict and never clear it: hashing at fewer ticks fills those caches at different ticks, so an in-place mutation after caching would show as a moved final hash. Also compare a run whose final state has all caches cleared. If any differs, STOP and report; do not adapt the test.
5. No existing test is weakened to pass. Tests that need per-tick hashes set the switch (see Q1), and none may pass by comparing lists of null (for example `tick_end_hashes` in test_replay_chunks_are_reproducible.py must assert no null).
6. A non-audit control shows the switch does not depend on replay richness when off.
7. u24's condition (#715 7251403989): one gate cell (for example crowded_frontier s46, audit mode) executed base against new under its own GO, with byte-identical gate metrics and final hash. Without it the post-3b gate run lands first.
8. Scope 4's profile-hash pins pass; `hash_callsite_inventory.py --check` passes; every document in Scope 7 is updated.

## Related Tickets
- TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK (#1013)
- TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE (#1014)
- TCK-20261006-PERF-M1-KERNEL-DIGESTS-VIA-SCHEDULER
- TCK-20261023-PAIRED-ARMS-RUN-WITHOUT-THE-PER-TICK-REPLAY-DIGEST
- TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE (the cause of the gate cell's STOP; filed in todos/ by this change, not fixed here)

## Related Docs
- docs/architecture/performance_optimization_decisions.md (PERF-D5)
- docs/engine/deterministic_execution.md, docs/engine/kernel.md, docs/engine/known_limitations.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE/owner_decision_2026-11-29.md

## Related Code Areas
- src/engine/kernel.py (_tick_once_inner, _phase_persistence), src/engine/checkpoint.py
- src/config/profiles.py, src/perf/benchmark_record.py (profile_hash)
- tests/unit/engine, tests/unit/perf, tools/rpg_measure/replay_digest_*

## Assumptions / Open Questions
- **Q1 (lead): is per-tick hashing on through audit_mode alone in any test or kit that needs it?** Yes, in tests (inspected at 13a648fd0, not executed; confirm by running with the switch off before editing any test, and report the red list):
  - test_canonical_digest_equals_reference.py: the kernel's-own-TICK_END test, the memo hits/len tests and the memo-audit tests, all through `rpg_gate_run.build_kernel` (audit_mode, replay on);
  - test_replay_chunks_are_reproducible.py: `tick_end_hashes` (would become null == null, a vacuous pass);
  - test_kernel_digest_via_scheduler.py: the computed-in-NORMAL test and the audit-forces-in-DEGRADED test, at tick 1;
  - test_hash_scheduler.py: the DEGRADED/SURVIVAL guard needs no switch; test_certification harness reasons count needs a check.
  Tests that loop and call `get_hash` themselves (test_seed_stability, test_canonical_signal_contract, test_executor_equivalence_long, ...) do not read the trail and need nothing.
  Kits: the RPG gate, paired arms and long-run harness hash start/final themselves or read `final_hash`: none needs the trail. tools/rpg_measure/replay_digest_arm.py + compare (the #1013 kit) compares chunk bytes and the memo: its finished evidence is unaffected, but a rerun must set the switch in both arms or its trail is null. It must refuse to run with the switch off rather than pass empty; that is part of this change. perf's out-of-repo kit: perf-planner's to check.
- **Q2 (lead): where does the switch live?** `RuntimeProfile.replay_digest_every_tick`, Scope 4. Tests that build through `build_kernel` set it with `kernel._profile = kernel._profile.model_copy(update=...)`, as they already set `_force_full_scan`; no gate-harness change.
- Extra `RUN_START` event: audit runs only, so signals are zeroed and the replay backlog cannot move a mode. It can move a saturation-driven chunk rotation by one event; check that no test pins it.
- mechanisms.yaml: if the changed-code advisory names an entry, report it to rpg-planner-ubuntu (content is u24's).

## Durable state, lifecycle and clocks
No new durable state. The switch is a frozen profile field read every tick. `RUN_START` is one replay event per run. The cadence reads the tick number only, never the wall clock.

## Implementation Notes
- The rule lives in `CanonicalHashScheduler` (`replay_digest`, `run_start_digest`, `REPLAY_DIGEST_CADENCE_TICKS`, `DigestStatus.NOT_COMPUTED_CADENCE`); the kernel asks it. `replay_digest` reads the tick from the state (plan.md section H).
- Switch: `RuntimeProfile.replay_digest_every_tick`, default False. `profile_hash` leaves out only this key and only when False; a replay-on benchmark record carries the key in its own copy of `identity.config.flags`.
- Intentional divergence 2.250 (Bounded). No digest value, scheme or baseline changed.
- Planner rulings and where they differ from Scope 7: plan.md sections F to I. `docs/engine/contracts/regression_and_verification.md:19` was not edited and `docs/engine/state_update_compaction.md:100` was check-only; both lines were stale before this change. The four docs/plans/architecture files carry lead's dated note (owner #715 7255089341) in place of line edits.
- Resync onto main 937a8af59 (#1025) by merge: both divergence entries kept (2.230 from main, 2.250 from this ticket), unchanged; the parsed combat ledger differs from main only in COMB-320.
- In the same change, on lead's approval: perf's correction of the 2026-11-29 timing series and the relaxed saving condition in the PERF-D5 cadence amendment (`docs/architecture/performance_optimization_decisions.md`).
- Saving (owner #715 7258239465): the "saving is measured" condition of 7251381014 is relaxed. This change lands without a saving figure and claims none. Two attempts gave no valid result: the first stopped on its swap-out rule (a correct stop), the second was invalid (faulty swap check; one arm had swapped). perf retries after the merge.
- Hand-orchestration docs search (`tools/gate_checks/docs_search.py`) over the changed source and tool files: among its hits, every unchanged line that mentions both a hash or digest and a per-tick frequency is in a proposal, a plan, a brainstorm page or a measurement history, not in a rule or contract doc.

## Test Summary
- AC1: `test_replay_digest_cadence.py` (`..._hashes_tick_0_and_every_100th_tick_only`, `test_run_start_is_in_the_written_replay_chunk`).
- AC2 and AC6: the same file (`test_a_live_run_hashes_nothing_inside_a_tick`, `test_a_live_run_status_per_mode_with_the_switch_off`, the scheduler table over mode, audit and switch).
- AC3 and AC4: probe after the resync, base tree at 937a8af59 against this branch at 8f8c01bcd (no later commit touches src, tests or tools), frontier_living_world and crowded_frontier, seed 42, 201 ticks. One final-hash value per world over base, switch off and switch on, four readings each (12775c8f..., 2f6718f6...). Switch on: TICK_END equals base at 201 of 201 ticks. Switch off: RUN_START, 100 and 200 computed, 100 and 200 equal base, every other tick not_computed_cadence; memo empty; no stale cached dict.
- AC5: edits to existing tests were approved before they were made (plan.md section F, test_plan.md section 2); no assertion was removed or loosened. Without the switch change, 16 existing tests turned red as listed before, plus one in the inventory test.
- AC7: Gate cell (#715 GO 7256536379, crowded_frontier s46, 5000 ticks, 4c571d2e6 against 8bf2d56e6): STOP on one replay-stream difference (chunk_0041 event 60, REFINED_UPDATE tick 4170). A (gate metrics, equal apart from sha) and B (final hash) equal. u24's lead ruled (#715 7256823050) that condition 7251403989 is met by A + B. Base-against-base control (#715 GO 7256884160): PASS on a frozen prediction, the same single leaf. The cell stays STOP.
- AC8: profile-hash pins in `test_replay_switch_identity.py`; `hash_callsite_inventory.py --check` passes; Scope 7 documents updated, with the differences listed under Implementation Notes.
- Before the resync, at 4c571d2e6, the six test sets showed no change against their baseline except new passing tests. Not passing there: 4 knowledge_search tests (also red on a base tree on this host); 3 certification long-run tests at their 600 s limit and 1 thread-leak teardown error, as in the baseline.
- Long run, limit of the evidence: a shortened throwaway copy (300 ticks after a 50-tick warmup) completed on base and branch with the same final_state_hash; the live replay path ran on 6 ticks. It does not stand in for the long-run test, so `runtime_stability` is not tested by this ticket.
- The pre-push set and gates are run again on the closed head; their results are reported in the PR body, not here.

## Files Changed
- src: config/profiles.py, core/state.py (docstring), engine/checkpoint.py, engine/kernel.py, perf/benchmark_record.py
- tools: perf/_profiling_common.py (docstring), perf/hash_callsite_inventory.py, rpg_measure/replay_digest_arm.py, rpg_measure/replay_digest_compare.py
- tests: new unit/engine/test_replay_digest_cadence.py, unit/perf/test_replay_switch_identity.py; edited tools/test_hash_callsite_inventory.py, tools/test_replay_digest_kit.py, unit/engine/test_canonical_digest_equals_reference.py, unit/engine/test_kernel_digest_via_scheduler.py, unit/engine/test_replay_chunks_are_reproducible.py
- docs: engine/deterministic_execution.md, engine/kernel.md, engine/known_limitations.md; architecture/performance_optimization_decisions.md, distributed_workers_adr.md, next_generation_engine_adr.md; four files in plans/architecture; parity_ledger combat_movement, infrastructure, social_narrative, strategic_cognition; guidelines/intentional_divergences.md; performance/benchmark_identity_schema.md, hash_callsite_inventory.md and .json; simulation_quality/event_type_coverage.md; testing/requirement_traceability.md; REGISTRY.yaml
- agent-working: the linked ticket in todos/

## Completion Summary
The replay state hash now follows the declared cadence, with per-tick hashing behind a switch that is off by default. Final hashes were equal wherever compared. The gate cell's result is STOP and stays so; AC7's condition is met by the ruling quoted above, and the cause of the STOP has its own open ticket. No saving is claimed. Outside audit mode, faster ticks can change when the governor lowers the runtime mode, so ordinary runs can differ.
