---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN
phase: done
date: 2026-11-30
tags: [combat, lifecycle]
---

# TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN

## Title
A dead body left above 0 hp heals and reads combat.alive True again, with its death record still set

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-11-30, HARD (death authority; own ticket by rpg-designer's rule, drafts/rpg-designer-zero-hp-sibling-rulings.md, 3727871d: any body with a death_record reading combat.alive True). REPRODUCED.

- EXECUTED (lane A, main 6d7b8f93c, scripted state, real pipeline; script /mnt/data2/rpg-measure/zero_hp_alive/zero_hp_alive_heal_periods_repro.py e078f02d, out_heal.json; rpg-planner read the verdict):
  - H1 (town tile, hp exactly equal to a lethal hit, the town heal's +1 lands in the same tick): the body is dead (combat.alive False, active False, death record COMBAT) at hp 1. At generation 85 natural healing returns +1, hp 2, and combat.alive is True; active stays False. It repeats about every 96 generations (6 heals and 7 HARD states in 600). Same at max_hp 1000 (30 heals and 31 HARD states in 300).
  - Living controls heal (6 in 600, 30 in 300), so it isn't vacuous. H2 (level-up from its own kill, hp 112 of 100): hp_gain returns 0 at hp >= max, NOT EXERCISED as a heal; class B only (dead with hp > 0).
- Mechanism (inspected): the passive branch runs for an inactive body on the lifecycle cadence (src/engine/apply.py:117), natural_healing.hp_gain refuses only hp <= 0 or full, and the write is alive=(new_hp > 0) (apply.py:137). What it does after is not shown: active stays False, so it doesn't act in the repro.
- The two sources of hp > 0 while dead: the town heal (town_resolution.py:99 reads the tick-start body) and a level-up (evolution.py).

## Scope
1. rpg-designer's ruling: what a dead body may never read, and where the fix lives (the passive branch skips a body with a death record / combat.alive False; and/or the town heal and level-up do not leave a body killed this tick above 0 hp; and whether hp > 0 while dead is itself a defect or class B).
2. Fix by that ruling, with tests on the repro shape, a living control and the hard-law flag from the zero-hp ticket if it covers this state.
3. Count states with a death record and combat.alive True in a gate world if a run is ordered (no run now). Docs, a divergence and parity in the same change.

## Out of Scope
- Any fix before the ruling and the owner's yes.
- The zero-hp ticket (its own fix, separate site).

## Acceptance Criteria
- No applied state has a body with a death record and combat.alive True; tests fail on main.

## Related Tickets
- TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
- TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION (done), TCK-20261001-DEFEAT-REBIRTH-CONVERTED-TO-DEATH-BY-PASSIVE-HP-GATE (done, 2.61), TCK-20261011-EVERY-LIVING-KIND-HEALS-NATURALLY-FASTER-AT-REST-ROW-65 (done)
- overlap scan: search_docs (dead body natural healing alive death record): those three are the family; none covers a heal on a body with a death record.

## Related Docs
- docs/simulation/lifecycle_systems_contract.md, docs/guidelines/intentional_divergences.md 2.59, 2.61, docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/zero_hp_alive/out_heal.json

## Related Code Areas
- src/engine/apply.py, src/engine/natural_healing.py, src/engine/town_resolution.py, src/engine/evolution.py

## Assumptions / Open Questions
- Whether a live world reaches it (a body killed exactly at the hit on a town tile, below max hp) is not counted.

## Durable state, lifecycle and clocks
- None new expected.

## Problem
A body that died at hp 1 (a lethal hit that left it at 1, or a same-tick heal) keeps `combat.hp > 0` with `combat.alive False`, `lifecycle.active False` and a death record. The passive branch in `src/engine/apply.py` still runs for an inactive body on the lifecycle cadence, natural healing grants +1 about every 96 generations, and the branch writes `alive=(new_hp > 0)`. The dead body then reads `combat.alive True` with its death record still set. Executed on main 6d7b8f93c by lane A: 6 heals and 7 such states in 600 generations (30 and 31 at max_hp 1000). A second, narrower hole: `patches.py` computes `alive=(new_hp > 0)` when `alive_set` is None, so a bare positive `hp_delta` on a dead body at hp 1 reads alive (DIRECT apply: hp 2, alive True; through `refine` the update never arrives).

## Approach
Owner yes #715 7281007424 item 2, designer ruling drafts/rpg-designer-dead-body-heals-ruling.md, plan text /mnt/data2/rpg-measure/zero_hp_alive/dead_body_heals_plan_text.md (bf3c4662).
(a) `apply.py` passive branch: a body whose `combat.alive` is False gets no heal, no starving drain and no `alive` rewrite; age and the rest of the branch keep running.
(b) `patches.py` CombatPatch: with `alive_set` None, `alive = new_combat.alive and new_hp > 0`; an explicit `alive_set` is untouched. Reachability through refine is NOT shown (two tries did not exercise it, and the living control did not level up); the direct-apply test is the evidence.
(c) `hard_law_monitor.py`: a second law id (a death record with `combat.alive` True) in its own pass over dirty ids BEFORE the inactive skip; kept a separate method from lane A's zero-hp flag.
Not changed: the heal writers (town heal, level-up +20), hp 0 on death, an explicit `alive_set=True`. A dead body with hp > 0 is class B, post-M1.

## Revert Path
Revert the PR: the three guards and the new law id are independent of data and of every pin; no state shape or registry changes.
## Implementation Notes
- 2026-11-30: rpg-designer ruling (drafts/rpg-designer-dead-body-heals-ruling.md): HARD, own branch, after the zero-hp branch, both before item 4 slice 1. Fix: (a) apply.py passive branch: a body with combat.alive False gets no heal, no drain and no alive rewrite; (b) patches.py:430 with alive_set None: alive = stored alive and new_hp > 0, only after a row shows it on main (a bare hp_delta on a dead body at hp 1). hp > 0 while dead is class B, post-M1. A second hard-law id (death record with combat.alive True, checked before the monitor's inactive skip) goes in this branch. Tests, mutants, own job R1-R3 are in the file.
- 2026-11-30 close notes (rpg-implementer-3): the passive health step was extracted into `_passive_health_step` in `src/engine/apply.py` so the apply ceilings hold (a first version of the guard pushed `_compute_entity_changes` over its complexity, function-length and class-length ceilings; no baseline was raised). The designer corrected its own ruling (drafts/rpg-designer-dead-body-zero-hp-kit-review.md 5d9495bf, L1): an OLD_AGE death records the death and deactivates the body but never writes `combat.alive`, so the law excludes OLD_AGE (a narrowing of the flag the owner approved, #715 7281007424 item 2). The old-age body reading alive is filed separately (TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE, post-M1).


## Test Summary
Result: 0 failed on the merged head e7e35d78c (main d4b81497d merged in, no rebase): monitor 1279 passed, 1 skipped, 1 deselected; fixes 61 passed; tests/unit/engine and the project-ending test 1738 passed, 3 skipped, 5 deselected; registry and static 348 passed; movement 189 passed; tests/architecture 262 passed; mypy rc 0; code health OK (3 new, 2 worse, 132 improved, 48 gone, 3361 unchanged, 5 report-only; the 3 new and 2 worse rows are jscpd duplicate blocks in files this change does not touch and were NOT compared with main). The earlier full gate on the pre-merge head b1bd79cdf (below) had 1 failed, the known flake `tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process` (TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN), 2 strict xfails in the wiring files, no xpass. Runs: gate `rpg_host_gate` rc 0 first, one process at a time, 3G cap, `-m "not slow and not extra_slow"` unless `-m ""` is stated; pre-merge tested head b1bd79cdf, pre-merge final head 4a10bf47a adds only docs and records (src, tests, data byte-equal).
- Red first (executed): the branch's final test file on an archive of main bb1e4a661's src: 12 failed, 10 passed (the two heal rows at max_hp 100 and 1000, the starving-drain row, the bare `hp_delta` row, the same-tick combat-update row, the law-fires row, the five every-other-cause law rows, the only-OLD_AGE-skipped row). Green on the branch: 23 passed (22 before the helper test was added).
- Mutants on the fixed test file (executed, each restored, worktree clean): helper guard dropped 6 failed (the dead-body rows plus the helper row); OLD_AGE exclusion dropped 2 failed; `patches.py` change dropped 2 failed. Before the extraction, dropping the inline guard gave 5 failed.
- Affected chunks: focus set 1348 passed, 1 skipped; tests/unit/engine 1724 passed, 3 skipped; combat + tactical 301 passed; movement 150 passed; tests/architecture 262 passed; mechanic_scenarios 149 passed, 2 xfailed; static + mechanism registry completeness + test_generate_registry 261 passed; mypy rc 0; import contracts 17 kept, 0 broken; code health OK (3 new, 2 worse, 130 improved, 48 gone, 3363 unchanged, 5 report-only; the first run FAILED on three `apply.py` rows of this change and was fixed by the extraction, no ceiling raised).
- Full gate on the tested head: tests/unit 1 failed (the flake above), 12000 passed, 6 skipped; tests/integration 1148 passed, 6 skipped, 2 xfailed; checkpoint/digest by name 279 passed; both wiring files with `-m ""` 13 passed, 1 xfailed, no xpass.
- Own job R1 to R3 (joint with lane A's Z1 to Z3; kit v4 `evidence/dead-body-zero-hp-ownjob-kit` c9a3eec2, S9 #715 7285981654 and its amendments; frontier_living_world s42 5000 t, plain then spied, never stacked; executed): H1 pass on all arms. Stage 1 on BASE (main bb1e4a661): R1 3576 dead-body states (= 2416 for body 14, ticks 370 to 2785, plus 1160 for body 50, ticks 3790 to 4949; summed from the JSON), R2 119665 dead heal calls, 2 nonzero, plus Z1 body 26 at tick 906; on the dead-body arm 4a10bf47a R1 0, R2 0 dead heal calls, R3 0 mismatches, Z2 0 violations and the calls rule held (max 2 calls, 0 KILL_REWARD seen by a later call). crowded_frontier and urban_political: hashes equal across the arms, Z1 and R1 NOT EXERCISED. Pin-cause trace (S9 #715 7296140596, script 25ed2d47 at 59cdf0e6): P-D passed (the per-tick trace's first differing call is 370, body 14 only: BASE alive hp 2, FIX dead hp 1; the 100-call hash rows first differ at 400); the P-Z bar on other differing bodies stopped on body 26's heir and was closed by the designer f6c4501c. Merged-head remeasure (S9 #715 7298891755, wrapper cba3c8aa, fork reader 8c79214f, head e7e35d78c, executed): every fork bar passed (merged = zero at calls 100, 200, 300; differs at 400; equals the dead-body arm at all 50 hash keys, so it never leaves it; final hash 1f467e2a8d40206d); R1 2416 to 0 (the BASE slot is out_v4_s1_zero, main's run: body 14 only; R2 121822 dead heal calls, 1 nonzero, there), R2 0 dead heal calls on the fix, R3 0, Z3 pass, Z2 0 violations over 32 deaths; Z1 NOT EXERCISED. The merged run (frontier s42, 5000 t, final hash 1f467e2a8d40206d) holds no zero-hp case: stage 1's dead arm's own Z1 count is 0 without the zero-hp fix, so nothing here tests the two fixes on one body. Z1 is NOT EXERCISED, not a pass. One seed, one world; crowded_frontier and urban_political were not run on the merged head. Deaths are world-fork differences, never balance evidence.
- Not shown: reachability of the `patches.py` hole through `refine` (two tries did not exercise it, and the living control did not level up; the direct-apply test is the evidence); whether a gate world reaches a dead body that heals (the own job counts it).

## Files Changed
- src/engine/apply.py (`_passive_health_step`: a body with stored `combat.alive` False takes no passive heal and no starving drain; the caller keeps the fatal tick's passive cause and the lifecycle write).
- src/engine/patches.py (`CombatPatch`: with `alive_set` None, `alive = alive and hp > 0`).
- src/observability/hard_law_monitor.py (`_dead_body_violations`, LAW-DEAD-BODY-READS-ALIVE: a death record whose cause is not OLD_AGE with `combat.alive` True, a pass before the inactive skip).
- tests/unit/engine/test_dead_body_takes_no_passive_heal.py (23 tests: heal rows with a living control, same-tick update, starving rows, direct bare `hp_delta` rows, the law rows including an inactive body and OLD_AGE, the helper row).
- docs/guidelines/intentional_divergences.md (2.256), docs/parity_ledger/combat_movement.yaml (COMB-364), docs/mechanics/02_combat_laws.md (§Death), docs/observability/hard_law_monitor.md (the law's row).
- This ticket, its stored artifacts (plan, investigation, test_plan), docs/REGISTRY.yaml, the working log and monitoring shards.

## Completion Summary
A dead body no longer heals, drains or reads alive again (divergence 2.256, COMB-364, ch02 §Death). BEHAVIOUR CHANGE for a dead body only: a body with `combat.alive` False takes no passive heal or starving drain and is not rewritten alive; a bare positive `hp_delta` does not read it alive (an explicit `alive_set` is unchanged); a new hard law, LAW-DEAD-BODY-READS-ALIVE, flags a record with a non-OLD_AGE cause and `combat.alive` True. Living bodies' healing and starvation are unchanged (same `hp_loss` and `hp_gain` calls in the same order). Owner decision #715 7281007424 item 2; the OLD_AGE exclusion narrows the approved flag on the designer's correction (5d9495bf) and must be visible in the S10 and the PR. Known gaps: the own-job counts R1 to R3 and the merged-head remeasure are in the Test Summary; dead bodies with hp > 0 (town heal, level-up) are class B, unchanged; the old-age body reading alive is filed post-M1; reachability of the patch hole through refine is not shown.
