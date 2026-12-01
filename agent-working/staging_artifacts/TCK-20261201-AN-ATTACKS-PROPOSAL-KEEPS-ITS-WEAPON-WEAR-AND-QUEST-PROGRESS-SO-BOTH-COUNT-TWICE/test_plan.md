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
