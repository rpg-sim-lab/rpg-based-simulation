---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
artifact_type: test_plan
tags: []
---

# Test plan

Written by rpg-implementer, 2026-12-01; NOTHING RUN for this plan. See plan.md for the test files mapped to the ruling's section 6 and the measure.

## Proof Plan
- level: mechanic scenario through the real tick (Kernel.tick_once), plus a unit test of the boundary allowlist, then the own job (P1-P4, L1) as its own S9.
- proof kind: regression, red first on a scratch copy of main, one mutant (drop the strip).
- oracle source: ch02 section 3 (wear -1.0 per landed swing), the HUNT quest count (one kill, one step), RPG-AUTH-001 (the Trust Boundary preserves only Navigation, Tasks, Interaction), PROG-077, designer 8020e8fb and 300e4b2e.
- expected effect: K -1.0/+1; N -1.0/0; A +1; a ready skill lands once and its second use before cooldown is refused with no cost; a brain decision keeps every field it keeps today.
- selected commands: pytest on the two new files plus the trust-boundary, quest, hunting, combat and architecture directories (marker filter: not slow and not extra_slow); mypy, make code-health, make import-contracts.


## UPDATE after the designer's rulings (8adecba1) -- SUPERSEDED in part (KEEP text), see CURRENT RULE below
Rows added to the mechanic scenario file: C1, C2, C3, E (see plan.md); D 0.0; S1 stamina read at state tick 5; AOE drains 10.0 once. P5 HARD joins the measure. V1 and V2 were run on main (kept-twice out bfa7930d; stage rows cabc8d8d).


## AMENDMENT rows (designer): I1, I2, B1 and the mutant
I1 stunned gatherer reset; I2 gatherer hit for >= 10 reset; mutants None and empty InteractionUpdate() fail I1, keeping progress_delta fails V1; B1 decision-tick +2 by reading (ticket only if it reproduces); P6 as in plan.md. Main-first scripts: wear_quest_interaction_repro.py was run (66760a9b: I1 NOT EXERCISED, I2 NOT PRODUCED) and is superseded by wear_quest_strip_rows_repro.py (run, d45eb2bf).

## CORRECTION (2026-12-01)
Main-first rows: S1, I1 (tuple wounds/scars) and I2 (`range` field) are in wear_quest_strip_rows_repro.py (sha e25fe365, RUN: out d45eb2bf; S1 equals expected, I1 and I2 produced); the earlier 30f8bbdc I1/I2 are superseded (I1 NOT EXERCISED, I2 SETUP FAILED). Branch rows: WORK and corpse EAT D 1 with no refused copy; SELL by the routing alone; "coin for one service only" kept.

## CURRENT RULE (2026-12-01; designer f7360bf1)
The interaction is kept as `replace(interaction, progress_delta=0.0)` (the target, kind and reset are kept; progress, the only summed field, comes from the routing alone), never None and never empty (the compactor prunes an empty one). The reader table, the BLOCKER rows (S1 real strip, I1, I2, row E with stunned EAT/SELL/paying WORK, WORK and corpse D 1 with no refused copy, coin for one service only), the mutants (None, empty, kept progress_delta) and condition 5 / the owner's 'any consumer = STOP' term (open, the lead's) are in plan.md's CURRENT RULE section; all rows run through the real kernel tick.

## CURRENT RULE addendum (designer review b771624e)
The final allowlist (task; navigation, `lodged_in_set` KEPT (KEPT because the designer does not widen the branch (read of af231cd9) and the allowlist the owner approved keeps navigation; owner 7297622212 covers ONLY the two consumers (the routing and actor_validity), NOT the bed claim); interaction with progress_delta 0.0; transfers []; nothing else), P6 with both halves (interaction progress, and at most one ACCEPTED TOWN_SERVICE / CARRIED_FOOD / CORPSE_FOOD transfer per body, tick and (kind, source) from accepted resolver results, BASE 0 doubles = NOT EXERCISED), the grant_beds reader line and the open bed-claim finding with rows R and RK are stated once in plan.md's CURRENT RULE. Tests: the allowlist unit row asserts the final allowlist; the services rows differ between main and branch: only EAT (carried, inn), REST's charge and REPAIR's charge double on main (SELL, WORK and the corpse meal deliver once, the extra WORK/corpse intent is refused); the branch has one intent, one delivery, one price each (per-action numbers in plan.md); (the mutant 'keeping lodged_in_set fails row R' is DROPPED; the FINAL block governs).

RK (bed-claim row, designer 2026-12-01): prints the attacker's outcome and readiness; NOT PRODUCED at check (2) is the expected outcome; `lodged_in_set` is KEPT (KEPT because the designer does not widen the branch (read of af231cd9) and the allowlist the owner approved keeps navigation; owner 7297622212 covers ONLY the two consumers (the routing and actor_validity), NOT the bed claim); row R is REPORTED and its mutant dropped; the R control is a BLOCKER (see plan.md). See plan.md.

FINAL (2026-12-01): `lodged_in_set` KEPT; row E stays a BLOCKER and both consumers go in the S10; row R REPORTED, its mutant dropped; the R control (one claim, one accepted REST, 20 -> 10, inn +10) is a BLOCKER; RK's hp on the branch is +5 (one bed) plus the same untraced +1 if it repeats, a different remainder is only reported; own ticket TCK-20261201-A-BED-CLAIM-SHIELDS-AND-LODGES-A-BODY-BEFORE-THE-BED-IS-GRANTED (P3).

## Expected outcome on main, per test and route (written before the red-first run; from reading and the executed rows; local and worker routes expect the same: a difference between routes = STOP)
RED needs a BEHAVIOUR reason; a red by import is "ERROR (import)" and is NOT evidence for its row. A GREEN where RED is listed, a RED where GREEN is listed, or a RED for another reason = STOP to rpg-planner (not an edit).
| test | on main | reason |
|---|---|---|
| tests/unit/engine/test_trust_boundary_act_allowlist.py (all, 6 + one per non-kept field) | ERROR (import) | `strip_act_proposal`, `ACT_PROPOSAL_KEPT_FIELDS` do not exist; counted as nothing |
| interaction file: mutant a, b, c, d | ERROR (AttributeError on `trust.strip_act_proposal`) | the module attribute does not exist; counted as nothing |
| origin file (a) strip called for the ACT body only (ACT, MOVE and a newborn BRAIN body, threads) | ERROR (AttributeError on monkeypatch) | same; not counted |
| origin file (b) owed grief write kept | GREEN (preservation) | there is no strip on main; the kernel's write is drained as today |
| effects K | RED | wear -2.0, quest +2 (executed, red-first run a3976ba1); stamina is NOT asserted: an armed body's kill refills hp and stamina to max (apply.py:657-690, a finding about main with its own repro) |
| effects N | RED | wear -2.0, stamina 10.0 |
| effects A (AOE) | RED | quest +2 (executed), stamina 20.0 by reading (execute_aoe_attack drains 10.0 on the own id twice) |
| effects R2 | RED | attacker 2 (refused on the dead target) keeps the proposal's wear -1.0 and quest +1 (executed a682d997 R2 row) |
| effects S1 | RED | the skill never lands: victim hp unchanged (executed a682d997 S1') |
| effects S2 | GREEN by reading | with the cooldown set by the first use, the second use is refused for the cooldown on main too (SKILL_ON_COOLDOWN); a RED here = STOP |
| effects S3 | RED | the skill never lands: hits == [] where [1, 4] is expected (ready again at state tick 5 + 3 = 8; skill_actions.py:48,104-110) |
| effects C1 | RED | the attacker learns the opponent twice (samples 2): the proposal's bundle and the routing's |
| effects C2 | GREEN by reading (deadline staged: urgency 0.595 at state tick 5, {} before) | urgency only (ENABLE_MEMORY_UPDATE ON in both runs, the urgency must have changed else NOT PRODUCED); memory_update read-through-merges whatever bundle is staged, so the learning-ON urgency equals the learning-OFF run; the opponent count is C1's. A RED = STOP |
| effects C3 | RED | the refused attacker's proposal ran on the tick-start state where the victim was alive and a conclusive kill taught a win that did not happen (samples 1) |
| effects D | GREEN (preservation) | executed d: delta 0.0 per slot on main with a landed hit; leather_armor TORSO (src/core/items.py:53) |
| effects AP | RED | unspent_ap 1 and strength +2 (the proposal's summed deltas); atk is reported, not asserted (a derived-stat recalculation can overwrite the delta, apply.py:645-690) |
| row E stunned ATTACK (would-be kill) | GREEN (preservation) | `execute_attack` calls `verify_attack_legality`, which refuses a stunned attacker (legality.py:280) on the worker's view, so the PROPOSAL itself is refused and carries nothing to leak (red-first run: GREEN) |
| row E stunned ALLOCATE_AP | RED by reading | no stun check in that action and actor_validity cleans neither identity nor attributes: unspent 3 -> 2, strength +1 (`assert (2, 1) == (3, 0)`), one GLOBAL_PROPOSAL; branch 3, +0 |
| row E dead at tick start | GREEN (preservation) | the body is not scheduled, so there is no proposal on main either |
| row E killed earlier in the same pass | RED by reading | the proposal was built on the tick-start state where body 2 was alive (hunt targets kind hero); the routing refuses it but the proposal's wear -1.0, quest +1, stamina (about 45) and learning (1 sample) are kept |
| row E stunned EAT carried / SELL / paying WORK | GREEN (preservation) | actor_validity cleans the proposal's `resource_transfers` and the routing refuses a stunned body: nothing delivered or paid, one GLOBAL_PROPOSAL |
| services EAT carried | RED | 2 resolver intents, 2 rations (executed bfa7930d) |
| services EAT at an inn | RED | 2 intents, charged 10 (executed) |
| services REST at an inn (beside and on-tile) | RED | 2 intents, charged 20 (executed, on-tile; beside by reading) |
| services REPAIR | RED | 2 intents, charged 60 (executed) |
| services S1 SELL | GREEN (preservation) | ONE intent (the proposal's copy), price-agnostic: gold 3p - tax, units -3, shop -3p/+3 with p read from the state before and after (the test registry prices iron_ore at 1, so p = 1, tax 0; the executed catalog repro read +25) |
| services WORK at its paying tick | RED | 2 WAGE intents, the 2nd refused IDEMPOTENCY_VIOLATION: `len(intents) == 1` fails (executed cabc8d8d) |
| services corpse meal | RED | 2 intents, the 2nd refused (executed) |
| services coin for one service (EAT, 5 gold) | RED by reading | ONE intent, accepted; the RED is the failure code: the proposal's meal spent the coin on the working body and the routing refuses its own (INSUFFICIENT_GOLD); hunger about 20.05 on the branch |
| services N1 (REST from beside the inn) | RED by reading (designer 9a993893) | 1 GLOBAL_PROPOSAL (UNTRUSTED_DIRECT_MOVEMENT) and last_failure_reason set; both lodge |
| services R control (beside and on-tile) | RED | 2 REST intents, gold 20 -> 0 (executed af231cd9) |
| interaction V1 | RED | progress +2 (executed) |
| interaction I1 | GREEN (preservation) | status kept, progress 3 -> 0, one GLOBAL_PROPOSAL (executed d45eb2bf) |
| interaction I2 | GREEN (preservation) | damage 39, progress 0, INTERACTION_RESET 1 (executed d45eb2bf) |

## Green-run read (designer 1999b585; green run 4 of 111 non-GREEN (two tests, both routes): S1 and S2 on both routes; the strip is not the cause)
| test | on main | on the branch | reason |
|---|---|---|---|
| effects S1 (hp, cooldown, wear only; no stamina) | RED | GREEN | the skill never lands on main (`the skill must land`); stamina is not asserted for an armed user: any identity update (a skill's cooldown) + a stat recalculation refills (evolution.py:37, apply.py:657-690) |
| effects S1u (the same skill UNARMED) | RED | GREEN | main: never lands; branch: lands once, cooldown set, stamina spent exactly the skill's cost (10.0) |
| effects S2 (`hp >= hp_mid`) | GREEN | GREEN | refused for the cooldown on both; the victim heals 1 a tick, so "no second hit" is hp not lower |

Moved at close (written at the move, 2026-12-01): the allowlist unit test id tests/unit/pipeline/test_trust_boundary_act_allowlist.py is now tests/unit/engine/test_trust_boundary_act_allowlist.py (a new tests/unit/pipeline directory was in no CI job path list, so tests/tools/test_ci_workflow_test_coverage.py failed; content unchanged, R100).
