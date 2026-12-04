---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
phase: done
date: 2026-11-29
tags: [lifecycle, combat]
---

# TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS

## Title
A newborn that sees hostiles stands still for its first ten ticks instead of fleeing, and once it flees it often doesn't get away.

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-29. HARD, M1 (owner #715 7243168993, option B: #1020 lands and this is fixed separately). Queued after PERC-02b (3b).
Found by the #1020 newborn-death diagnosis. Pre-registered rules: drafts/rpg-designer-newborn-deaths-read-preregistration.md (04c29997). Data: /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md (7522a687, lane C, executed). Designer read: drafts/rpg-designer-newborn-deaths-read.md (d697e246, recounted from the traces, executed). The read classes newborn 40 as H4: "the newborn perceived its attacker and did nothing for 3 or more ticks".
Facts (executed, from tests/integration/world/test_controlled_natural_path_newborn_in_a_group.py's scenario):
- **On the #1020 head 5a2248ca8:** newborn 40 is in WANDER from t121 to t130, standing still at (36,17). It perceives its later killer (body 1) by sight at Manhattan 4, with 7-8 hostiles at a nearest distance of 2. RETREAT starts only at t131.
- **On main 6331ff211, the same pattern:** the surviving newborn 40 is in WANDER from t121 to t130 with a hostile at Manhattan 3, then RETREAT at t131. So it predates the calibration.
- **Second finding (reported, not classed): a retreat that doesn't get away.**
  - On main, newborn 39 is in RETREAT for 63 ticks on one tile (hp 40→8).
  - On #1020, 39 bounces between (40,12) and (40,13) from t129 to t150, and 40 does the same from t135 to t144, while both take hits.
- **Context (inspected):** AGENCY-07 / divergence 2.76 rules that a cautious body flees a PRESENT threat (one closing within THREAT_RANGE or hitting), not a hostile merely perceived. PERC-02b keeps that rule for observables. So "hostiles in sight but none closing or striking" may be the ruled behaviour, and the ten-tick wait may coincide with a birth-time clock (t121 = birth + some window).

## Scope
1. **First step (diagnosis, executed):** say why SAFETY_PRESSURE_RETREAT (src/engine/tactical_threat.py::safety_retreat_warranted) and the panic/low-hp branches don't fire for newborn 40 from t121 to t130. Candidates to rule in or out:
   - no hostile counts as a present threat yet (nobody closed or struck);
   - a newborn-specific state (life stage, a birth grace, no task yet) skips the tactical evaluation;
   - the retreat waits on a cadence or clock.
   Name the code path, with file:line.
2. **Design question for rpg-designer** before any fix: should a newborn (or any body far weaker than a perceived hostile) flee on sight, as an exception to AGENCY-07? Or is the fix narrower, e.g. a newborn evaluated from its first tick?
3. **The retreat that doesn't get away:** say why the retreat holds one tile or bounces between two under hits. Relate it to the existing retreat-destination tickets below; fix it here or split it out, as the designer rules.
4. Fix as ruled, with tests: a newborn in sight of an acting hostile starts its retreat within a ruled number of ticks; a retreating newborn's distance from its attacker grows when it has room to move.

## Out of Scope
- Parents defending their young: TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG (post-M1 cognition).
- Predation balance (how often young are taken). That's balance, after M1.

## Acceptance Criteria
- The diagnosis names the code path that holds newborn 40 from t121 to t130 (file:line, executed on the scenario).
- The designer's ruling on the AGENCY-07 exception is recorded before code.
- After the fix, on the same scenario on main, newborn 40 retreats within the ruled number of ticks of perceiving an acting hostile. The bounce/no-escape is fixed or split, per the ruling.
- The #1020 SETUP re-drive in test_controlled_natural_path_newborn_in_a_group gets reviewed: once the fix lands, can the hostile-free setup be relaxed?

## Related Tickets
- TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT (#1020: where this was found; its known-limits line cites this ticket)
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (#1019: births and the integration test)
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (3b: observable threat; this queues after it)
- TCK-20261007-SAFETY-DISPOSITION-TRIGGERS-RETREAT-ON-SIGHT-AGENCY-07 (the present-threat rule)
- TCK-20261019-RETREAT-DESTINATION-NEEDS-A-REGION-WOUNDED-SUBJECTS-IN-UNCLAIMED-SPACE-CANNOT-FLEE, TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT, TCK-20261021-TWO-SUBJECTS-HOLD-A-MUTUAL-THREATENING-FLEE-STANDOFF (retreat-motion candidates for finding 2)
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
- overlap scan: search_docs and graphify (safety_retreat_warranted, present_threat_to, tactical_avoid._retreat). There's no existing newborn-flee ticket; the retreat-motion tickets above are candidates for finding 2, not duplicates of finding 1.

## Related Docs
- docs/world_rules/knowledge-agency/agency-decision.md (AGENCY-07)
- docs/guidelines/intentional_divergences.md 2.76, 2.200
- docs/mechanics/04_strategic_cognition.md (Standing Needs Escalate; retreat)
- docs/engine/contracts/tactical_contract.md §4

## Related Stored Artifacts
- /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md (7522a687)
- drafts/rpg-designer-newborn-deaths-read.md (d697e246), drafts/rpg-designer-newborn-deaths-read-preregistration.md (04c29997)

## Related Code Areas
- src/engine/tactical_threat.py (safety_retreat_warranted), src/ai/goals/present_threat.py, src/engine/tactical_avoid.py (_retreat), src/engine/tactical.py, src/world/births.py

## Assumptions / Open Questions
- Is the t121-t130 window tied to the birth tick (a grace or first-evaluation delay) or to the hostiles' behaviour? The first step answers this.
- Does an AGENCY-07 exception for the very weak need an owner ruling? The designer says.

## Durable state, lifecycle and clocks
- To be stated at plan time. Any newborn grace or age-gated rule reads the life stage from data (TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA), never a code constant.

## Implementation Notes
- 2026-11-30, the designer's ruling: drafts/rpg-designer-newborn-flee-ruling.md (7b668cf8; code a6500f95e inspected, pre-3b traces recounted, nothing re-run).
  - Cause: not an exception and not a grace. The brain cadence (scheduler.py `_throttled`, cadence.py should_run) lets an idle body decide only when (tick + id) % 10 == 0. All four newborns acted right after their first such tick (waits 0, 9, 0, 9). The title's "ten ticks" is that wait.
  - R1: AGENCY-07 stays. No flee on sight, no life-stage, species or person test. No owner ruling needed.
  - R2, this ticket's fix: the scheduler treats a body as woken when state.tick == lifecycle.birth_tick + 1 and lifecycle.parent_a_entity_id is not None (not birth_tick alone: world-generated bodies have 0). It changes when, not what. Law for ch04: "A body born into the world makes its first decision on the first tick it exists; from then on it decides on its cadence." Docs: ch04, a divergence entry (Bug Fix), a parity row, and one limits line (risen, raid and spawned bodies, with a SKIPPABLE ticket).
  - First step, still to EXECUTE: on main after 3b, name newborn 40's present_threat_terms on its first state (needs a host slot). If it's empty there, staying is the law and the test needs a scenario with a term.
  - Acceptance: in flight in the state after birth + 1, given a present-threat term. Tests 1 to 5 and the mutant are in the ruling.
  - A moved hash in a world with births is expected, and its repin is an owner ask. A hash change in a world with NO births is a STOP.
  - Scope item 3 is SPLIT: TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS. The #1020 SETUP is not relaxed by this ticket.
  - The wider wake (any idle body, a perceived threat) stays in TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (parked, owner-confirm).

## Test Summary
Executed (rpg-implementer-3, 2026-11-30), S10 filter "not slow and not extra_slow", outputs in /mnt/data2/rpg-measure/newborn_flee/:
- Red then green: on main a6500f95e (after 3b, before the change) the new unit file failed 22 of 48 and the kernel file 2 of 5 (the struck off-cadence id 21, and the mutant test, which fails there only because the attribute does not exist). On the branch: unit 48 passed, kernel 5 passed, including the semantic mutant (rule patched off: id 21 does not flee, id 29 does).
- Executed read, controlled natural-path scenario on main a6500f95e (terms uncapped: 10 perceived bodies; the decision uses perceived_neighbours' cap of 5, so OUTMATCHED may not hold under the cap; re-reading with the cap is SKIPPABLE): state tick 121 == birth_tick 120 + 1 for both. Newborn 39, t121: 8 threats, terms TARGETED, CLOSING; first change t122 (SAFETY_PRESSURE_RETREAT). Newborn 40, t121: 8 threats, terms TARGETED, CLOSING, OUTMATCHED; first change t131 on main (6 threats at t131), t122 on the branch (wait 9 -> 0).
- Totals: tests/unit/engine 1669 passed; tests/unit 11928 passed, 1 failed; tests/integration 1148 passed, 2 xfailed; tests/architecture 262 passed; tests/mechanic_scenarios 149 passed, 2 xfailed; checkpoint+digest 279 passed; mypy rc 0; code health rc 0; import contracts 17 kept.
- The one red: tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process, passes alone (9 passed): the known TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN.
- Pinned hashes: no pinned test failed, so no pin moved. I did NOT check which pinned worlds had births in the window, so this is not a claim that a birth world was exercised.
- Wiring check: tests/integration/campaigns/test_catalog_entity_spawn_wiring.py with -m "" (slow included) on head 8e2350c7f: 13 passed in 65.19s (executed 2026-11-30, /mnt/data2/rpg-measure/newborn_flee/wiring.out).
- Gaps: other slow tests are deselected throughout; no gate world run; the parity-ledger baseline "tighten" is left alone, by the planner's ruling.

## Files Changed
- src/engine/scheduler.py
- tests/unit/engine/test_born_body_decides_on_its_first_tick.py, tests/mechanic_scenarios/test_newborn_first_decision_through_the_kernel.py
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md (2.251), docs/parity_ledger/strategic_cognition.yaml (STRAT-361)

## Completion Summary
A born body now makes its first decision on the first tick it exists (state tick == birth_tick + 1 with a parent and no held action), skipping the brain cadence. It changes when, not what: AGENCY-07 stands. Limits: risen, raid and spawned bodies keep the wait (TCK-20261130-A-RISEN-RAID-OR-SPAWNED-BODY-WAITS-FOR-ITS-FIRST-DECISION); a later threat can still wait up to nine ticks (TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET); the held-retreat distance problem is TCK-20261130-A-HELD-SAFETY-RETREAT-MAKES-NO-DISTANCE-UNDER-HITS.
