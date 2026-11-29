---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
artifact_type: plan
date: 2026-11-29
tags: []
---

# plan: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE

Stage 1. No src code until rpg-planner-ubuntu approves. Authority: #715 7251381014 (governs), lead readings 7251403989. Facts and evidence: investigation.md.

## A. Where the ticket needs a change or a ruling

1. **Q1's expected red list is right, but not enough.** test_replay_chunks_are_reproducible.py stays green and compares nulls (executed). It needs the switch and a no-null assert.
2. **"RUN_START is not a TICK_END, so counters are unaffected" has one exception.** One test counts payloads that carry `digest_status` (13 against 12). Fix: filter on `event_type == "TICK_END"`, keep the 12, and assert separately exactly one RUN_START equal to the reference at tick 0. **Ruling asked** (it edits a test expectation).
3. **`make_perf_profile` cannot be pinned as written:** its hash depends on the host's hardware class. The test fixes `detected_hardware_class` to CLASS_B and pins that literal.
4. **The #1013 kit.** (a) "Refuse to run with the switch off" must not break its base arm, whose tree has no switch field and hashes every tick. Proposal: if `RuntimeProfile.model_fields` has the field, the arm sets it True and raises unless it reads back True; if not, the arm runs as today. In both cases `replay_digest_compare.py` voids a cell when any `TICK_END` hash is null, so an empty trail cannot pass. (b) RUN_START exists on the new tree even with the switch on, so base and new chunk bytes differ by one event. Proposal: the compare removes `RUN_START` events from the byte comparison and records their count, which must be 0 for base and 1 for new. **Ruling asked.**
5. **More documents than Scope 7 lists:** COMB-320, SOC-263, STRAT-268, regression_and_verification.md:19, requirement_traceability.md:80, event_type_coverage.md:396. All go into this PR. The last two files have no owning seat.
6. **tools/perf/hash_callsite_inventory.py** must learn the two new scheduler methods, or the kernel's replay call site drops out of the inventory. It is perf's file: **perf-planner's ack asked**, through you. I would regenerate the generated block and update the K4 text (207-218); the dated 2026-10-03 audit text stays.
7. **Small edge, no change proposed:** with a one-item replay buffer RUN_START is evicted before the first rotation. I will state it as a limit if you want it stated.

## B. src design

### B1. checkpoint.py: the whole rule lives in the scheduler
- `REPLAY_DIGEST_CADENCE_TICKS = 100`: a separate constant from `CANONICAL_MEMO_AUDIT_PERIOD`, though both are 100 today.
- `DigestStatus.NOT_COMPUTED_CADENCE = "not_computed_cadence"`.
- `ProofDigest.replay_payload()` returns `{"hash", "scheme", "digest_status"}`, used by both events.
- `CanonicalHashScheduler.replay_digest(state, tick, *, policy, audit_mode, every_tick, memo) -> ProofDigest`:
  1. today's policy would not hash (`not (policy.replay_allowed and (audit_mode or policy.replay_richness == "FULL"))`): `not_computed_by_policy(tick)`;
  2. `every_tick`: `self.compute_digest(state, tick, reason="replay", memo=memo)`;
  3. `audit_mode and tick % REPLAY_DIGEST_CADENCE_TICKS == 0`: `self.compute_digest(state, tick, reason="replay")`, no memo;
  4. otherwise a `NOT_COMPUTED_CADENCE` record. `compute_digest` is not called.
- `CanonicalHashScheduler.run_start_digest(state, *, policy, audit_mode) -> Optional[ProofDigest]`: a memo-free `compute_digest(..., reason="replay")` when `audit_mode and policy.replay_allowed and state.tick == 0`, else None. It does not depend on the switch.

### B2. kernel.py
- Add `CanonicalHashScheduler` to the existing import at line 27; drop the local import in `_phase_persistence`.
- `tick_once` calls `self._emit_run_start()` before `_tick_once_inner()`, so it is outside every phase timer. The method asks `run_start_digest` and emits `TraceEvent(tick=0, system="KERNEL", event_type="RUN_START", payload=digest.replay_payload())` when it gets one. "Once" follows from `state.tick == 0`; no new attribute. (A first tick that raises before advancement leaves the tick at 0; a retry on such a kernel would emit again. I know of no caller that retries.)
- `_phase_persistence`: one `replay_digest(...)` call with `every_tick=self._profile.replay_digest_every_tick`; `raise_if_stale` only when `self._audit_mode and every_tick`; `TICK_END` emit condition, `on_tick_end` unchanged.
- `shutdown` unchanged.
- Size: estimated net +5 to +6 lines against 7 (file) and 8 (class) free; `_tick_once_inner` untouched. If it does not fit I stop and report: no ceiling change, no joined lines.

### B3. Switch and record identity
- `RuntimeProfile.replay_digest_every_tick: bool = False` (src/config/profiles.py); `RPG_REPLAY_DIGEST_EVERY_TICK` works through the ConfigLoader bool path.
- `profile_hash`: pop only `replay_digest_every_tick`, only when False; comment cites this ticket and says that code changes are tracked by `engine.commit`; docstring updated.
- **Record separation, as the ticket's Scope 4 fixes it:** when the run has replay on (`not subject.flags.get("no_replay")`, the test `observer_level` uses), `collect_identity` writes `replay_digest_every_tick = profile.replay_digest_every_tick` into the record's copy of `identity.config.flags`, never into `subject.flags` or the kernel's flags. Replay-off records are unchanged. I do not repeat the baseline `no_replay` check.
- Docstring of `contract_kernel_args` (tools/perf/_profiling_common.py), acked by perf. The switch is not set in profile_engine.py or the long-run harness.

### B4. Tests: see test_plan.md. Kit: A4.

## C. Docs and ledger
- Files and lines: investigation.md section 3. Not edited: docs/plans/architecture (list only; lead takes the route to the owner before the push ask), the history lines, rollout_flag_decisions_m1.md.
- ADR text: apply lead's draft exactly after checking its sha256 `49f1f40e3e20fa8a834a80c3502b64dfa4627ecca12d953dc45b9b129557b83e`.
- Parity: edit the six entries through the ledger writer tool, check the diff size, regenerate views.
- Docstrings: `CanonicalHashScheduler`, `CanonicalFragmentMemo`, `not_computed_by_policy`, the `CANONICAL_MEMO_AUDIT_PERIOD` comment, `to_canonical_dict`.
- intentional_divergences: I expect **none**. No Bible chapter or world rule states a replay hash cadence (executed grep of docs/mechanics and docs/world_rules: no hit). deterministic_execution.md is an engine contract and its stated cadence does change. The ticket's rule ("only if a Bible or contract statement is changed in behaviour") can be read as requiring an entry for that. **Ruling asked**; my proposal is one entry in block 2.250-2.299, rationale class Bounded, owner decision 7251381014, verification path the new cadence tests.
- Run the docs search and `make docs-registry`; `make knowledge-index-update`.
- PR text: outside audit mode, faster ticks can change when the governor lowers the runtime mode, so ordinary runs can differ. Also: RUN_START adds one event per audit run.

## D. Order of work after approval
1. Cherry-pick perf's c34845086, 8012a9717, 10480b7ca, adding the ticket id to the first two subjects.
2. Failing tests first (cadence, live, pins, identity).
3. checkpoint.py, kernel.py, profiles.py, benchmark_record.py.
4. Edit the existing tests (test_plan.md section 2) and the kit.
5. AC3/AC4 base-against-branch probe. **Any difference: stop and report; no test is adapted.**
6. Docs, ledger, ADR text, inventory.
7. The same six sets under the same limits, then the pre-push set; code-health and import contracts last, on the committed tree.
8. Report the head to rpg-planner-ubuntu. No push, PR or gate cell without its own approval; AC7's cell needs its own run GO.

## E. Scope guards
No digest value, scheme or baseline change. The memo and its audit are not deleted. CLAUDE.md's determinism rule is untouched. No cadence hash with replay off. No new durable state. No sealed run dir or sealed kit evidence is edited. No perf saving is claimed (perf measures under its own GO).

## F. Planner rulings, 2026-11-29 (plan approved; these replace anything above that differs)
- Approved: test_plan section 2, including the 13-against-12 edit (filter on `TICK_END`, keep `== 12`, assert exactly one RUN_START equal to the tick-0 reference, keep the status and hash asserts on both).
- Kit (replaces A4(b)): the arm document records whether the tree's `RuntimeProfile` has the field. The compare expects 1 RUN_START when it does and 0 when it does not. Any other count, or any null `TICK_END` hash, voids the cell. A chunk boundary shifted by RUN_START voids the cell with that reason. The RUN_START hash is compared when both arms have it. One test per rule. Lead requires the per-arm count check.
- intentional_divergences: one Bounded entry in 2.250-2.299, the first free number on origin/main at commit time; cite deterministic_execution.md, #715 7251381014 and the cadence tests; no Bible claim.
- regression_and_verification.md:19: no edit.
- requirement_traceability.md:80 (released, lead #715 7253019674): "... identical hash at every tick where it is computed across independent runs", then the PERF-D5 cadence and the switch for a per-tick check. It must not read as weaker about the state itself. event_type_coverage.md:396: one RUN_START row beside TICK_END.
- COMB-320, SOC-263, STRAT-268: text to final-hash and declared-cadence only, stale kernel lines refreshed, no status change. RUN_START and the cadence go into an INFRA entry where they fit; a new entry only if none does.
- known_limitations states the one-item-buffer RUN_START eviction, and that a first tick raising before advancement would emit RUN_START again on retry.
- An executed check that the switch survives the profile rebuild at src/certification/harness.py:296.
- Merge origin/main (8bf2d56e6 at the ruling; merge, never rebase) before the pre-push set, not earlier.

### A6 (perf-planner's ack)
- tools/perf/hash_callsite_inventory.py: add `replay_digest` and `run_start_digest` to `MECHANISM_CLASSES` with label descriptions, and add `compute_digest`, `replay_digest`, `run_start_digest` to `_PREFILTER`. One small test.
- K4 (replaces "update the K4 text"): the dated 2026-10-03 lines stay; append a dated "Update 2026-11-29" paragraph under K4. Regenerate the generated block and the json from the committed tree.

### Order (replaces section D steps 2-4)
New tests, then src and the inventory tool, then the six sets **plus tests/tools** on the real code. Any red beyond the 16 and the inventory assert goes to the planner before any existing test is edited. Then the existing-test edits and the kit.

## G. Long-run live path (planner and lead)
On the real change, a throwaway copy of `test_long_run_runtime_stability` with fewer ticks, base and branch, one at a time, 3G, under about 10 minutes per arm; the test and its limit are not edited. Report tick count, completion and outcome per arm; a timing difference is not a verdict. If it does not fit, the PR says it was not exercised.

## H. Implementation change to B1 (pre-push, 2026-11-29)
`replay_digest` takes no `tick` argument: it reads `state.tick`, as `run_start_digest` does. The code-health gate rejected the six-argument form (ruff PLR0913, limit 5) and the argument was redundant; no limit or baseline was changed.

## I. docs/plans/architecture (replaces the "not edited" line in section C)
Owner ruling #715 7255089341: lead drafts one dated note, and the same block is inserted after the H1 in conformance_suite_design.md, distributed_workers_experiment_design.md, next_generation_engine_feasibility_review.md and engine_execution_modes_proposal.md. Source: main checkout .claude/handover/drafts/lead-planner-hash-cadence-arch-plan-notes.md, sha256 141cac89a8bf7282f5c6fe2fde07cb6f31a4939202273735018c0bb15fa90966. Nothing else in those files changes. architecture-planner may revise later.

