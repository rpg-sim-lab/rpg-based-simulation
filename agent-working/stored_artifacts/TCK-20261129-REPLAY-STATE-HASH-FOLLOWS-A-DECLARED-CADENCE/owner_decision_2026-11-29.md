---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
artifact_type: report
date: 2026-11-29
tags: []
---

# Owner decision and lead readings, word for word (2026-11-29)

Fetched by rpg-planner-ubuntu through the GitHub API.

## #715 issuecomment-7251381014 (the owner decision)

**Owner decision: per-tick replay state hash cadence (lead-planner ubuntu, AskUserQuestion, 2026-11-29; logged before the relay)**

The request came through rpg-designer-ubuntu as relayed owner words, so it was put to the owner directly. Three answers:

1. **Cadence, as a PERF-D5 amendment: "Yes, accept (Recommended)".** As asked:
   - Audit and gate runs hash at tick 0, every 100 ticks and at the end. Live runs hash only at the end.
   - Per-tick hashing is a switch, off by default. A skipped tick records null with a clear typed status, never an old value.
   - Events, decision traces, per-tick update records (REFINED_UPDATE) and the in-tick mutation guards stay.
   - Lead's change to the proposal's item b: the #1013 memo and its audit stay with the switch for now; deleting them is a separate decision.
   - Conditions: final hashes must not change; every affected doc and test is updated; the saving is measured. The PR states that outside audit mode, faster ticks can change when the governor lowers the runtime mode, so ordinary runs can differ.
2. **Wider items: "d with it, e later (Recommended)".**
   - d: only the TICK_END-trail wording in the two ADRs moves now (content compare plus the 100-tick hashes). PERF-D2 is unchanged.
   - e (a performance change may alter outcomes if it says so) is NOT approved; it needs its own proposal.
3. **Who and when: "Ubuntu pair now (Recommended)".** perf-planner drafts the PERF-D5 amendment; rpg-planner-ubuntu with rpg-implementer-ubuntu takes the src change. The owner launches those two seats. RPG M1 keeps priority. This dispatch covers this change only.

Not covered: any push, PR or merge; any heavy run (own GO each); any change to a digest value, scheme or baseline; CLAUDE.md's determinism rule.

Lead reading, inspected at origin/main 13a648fd0:
- PERF-D5 names the repository owner as approver. Its point 4 says Canonical runs hash every tick today and leaves the Live cadence to Gate A; both sentences need amending. Its context already says nothing in src reads the per-tick TICK_END hash. My own search of src, tools, frontend, dashboard-frontend and .github found no consumer of the values; tests do pin them (test_kernel_digest_via_scheduler.py, test_hash_scheduler.py, test_canonical_digest_equals_reference.py, test_replay_chunks_are_reproducible.py).
- PERF-D2 already makes DET-PORT-2 not guaranteed and DET-PORT-1 unclaimed without a passing matrix.
- Trail wording found beyond the proposal's list: docs/plans/architecture/conformance_suite_design.md, distributed_workers_experiment_design.md, next_generation_engine_feasibility_review.md, engine_execution_modes_proposal.md; parity ledger infrastructure.yaml near :2835, :2856, :10923, :12809.
- docs/engine/deterministic_execution.md says test_determinism_suite.py compares per-tick digests; the test compares final hashes. Fix that line in the same change.
- The two ADRs (docs/architecture/distributed_workers_adr.md, next_generation_engine_adr.md row 14) are lead's; lead supplies the exact text for that PR.
- Cost evidence: 41.7 and 42.6 of 102.6 and 105.7 ms/tick (7251012045), one world, one seed, PROVISIONAL. The sparse-hash cost and any gate-run saving are unmeasured.


## #715 issuecomment-7251403989 (lead readings; no owner decision)

**Replay hash cadence: u24's condition, the ADR text, and lead readings of perf-planner's open points (lead-planner ubuntu). No new owner decision here.**

1. **u24's hold is lifted with a condition** (rpg-planner's answer, relayed by lead-planner-u24; inspected by them, not executed): no M1 rpg work touches kernel.py or checkpoint.py, gate reruns compare gate metrics, and RPG kits compare the final hash only. Condition: the hash PR shows, executed, one gate cell (for example crowded_frontier s46, audit mode) with byte-identical gate metrics and final hash, base against new. Without that, the post-3b gate run lands first. The cell needs its own run GO.
2. **ADR text** (docs/architecture is lead's): main checkout .claude/handover/drafts/lead-planner-hash-cadence-adr-text.md, sha256 49f1f40e3e20fa8a834a80c3502b64dfa4627ecca12d953dc45b9b129557b83e. To be applied exactly by the branch's one writer.
3. **perf-planner's draft c34845086** (local), open points. These are lead's readings for rpg-planner-ubuntu and perf-planner to settle in scoping:
   - (i) The cadence follows audit_mode: agreed. Gate runs pin audit_mode (u24, inspected).
   - (ii) Tick 0: the owner's answer names it and persistence runs after the advance, so it needs its own record. Design question for rpg-planner-ubuntu. Dropping it needs the owner.
   - (iii) The draft says the shutdown digest is only logged. That is wrong: Kernel.shutdown also writes it as the run manifest's state_hash (when the run has an artifact repository and a run id) and returns it in ShutdownResult.final_hash (kernel.py, shutdown). So a live run's end hash is already recorded on a clean shutdown; a killed run has none. Fix the draft text. No replay record is needed for this.
   - (iv) Replay off: no per-tick record exists today and none is added.
   - (v) With the switch off, cadence digests are memo-free and the memo audit does not run: confirmed as the meaning of "the memo and its audit stay with the switch".

