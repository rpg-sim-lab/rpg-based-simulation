---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA
phase: done
date: 2026-12-01
tags: [combat, progression]
---

# TCK-20261201-GAINING-XP-WITHOUT-A-LEVEL-REFILLS-AN-ARMED-BODYS-HEALTH-AND-STAMINA

## Title
Gaining XP without a level refills an armed body's health and stamina

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Filed by rpg-planner on 2026-12-01 on rpg-designer's class and text (drafts/rpg-designer-xp-refill-class-and-ticket.md, 0159e020). A parity divergence in core combat. The owner answered it: M1, after the strip (below).

EXECUTED by lane A (#715 7300328189, main b7ae07560, out_xp_refill.json df88752e), one staged tick per row, frequency not counted:
| row | XP | level | hp | stamina |
|---|---|---|---|---|
| A armed, kills | 0 -> 10 | 1 -> 1 | 100 -> 112 (= max) | 50 -> 100 (= max) |
| B unarmed, kills | 0 -> 10 | 1 -> 1 | 100 -> 100 | 50 -> 42 |
| C armed hit, no XP | 0 | 1 | 100 -> 100 (max 112) | 50 -> 42 |

The bodies in that table are hand-made: max_hp 500 is re-derived to 112 in A and C, so the size of that hp change says nothing.

EXECUTED on a compiled frontier body with derived max_hp (#715 7300418150, out_compiled_refill.json 36ad7ad0; an armed non-lethal hit left max_hp 100 unchanged): A' armed kill hp 50 -> 100, stamina 50 -> 100, level 1 -> 1; B' unarmed 50, 42; C' armed non-lethal 50, 42; D' a real level 50 -> 111 (max 111), stamina 100 (documented, kept). One staged tick each; frequency not counted.

CORRECTION (designer 1999b585): the trigger is wider than XP: ANY identity update on the body in a tick whose stats are recalculated (weapon wear, a wound it takes, an attribute change). EvolutionSystem writes evolution_level_set for any identity update (evolution.py:37). Executed: XP (A', A) and a landed skill's cooldown (S1, stamina only). By reading, not executed: creature territory maturity (creature_territory.py:86), AP allocation, a role change, a learned recipe; a body wounded in the tick it also has an identity update goes to max hp after the hit. The fix is the same one condition.

Owner "M1, after the draft fix (Recommended)", #715 7300561524 (ask cfb0f713): one condition (refill only when the level really rises); the level-up refill stays; its own short branch after the strip lands; red and green in one tick; each repin a separate owner ask; it doesn't hold the strip. The plan must say which code-read triggers (role change, AP spend, territory maturing, a wounded body with such an update) the one condition covers; anything wider comes back to the owner. No code before the strip lands.

## Scope
1. `ApplyPath._apply_entity_update_to_dict` refills when `update.identity.evolution_level_set is not None`; EvolutionSystem sets that field to the current level on every XP gain. Refill only when the level really rises (the test stats_dirty already uses beside it). Nothing else in derived stats changes; hp still clamps to max.

## Out of Scope
- Whether a level-up should refill (a documented source), its size, and balance. The act-proposal strip.

## Acceptance Criteria
- Also: a landed armed skill leaves hp and stamina as the act left them; a body wounded in a tick with an identity update keeps the wound's hp. The own job's refill counter judges "no level gained" whatever the trigger, split by trigger kind (XP, cooldown, other).
- Rows A, B, C through the real tick, both routes: A's hp unchanged, stamina 45 + regen only after the strip; a real level-up in an armed kill still refills; an armed kill with XP and a wound in one tick; quest XP with an equipment change; an already full body unchanged; a killer that dies in the tick keeps its dead hp (class B, REPORTED). Mutant: dropping the level test fails A.
- Own job (3 worlds, s42, BASE and FIX): refills with no level, BASE > 0 in a world = exercised, FIX 0 HARD; deaths and fights REPORTED.
- Docs: Bible 01 line (XP alone restores nothing; a level-up restores health and stamina in full), parity row, divergence (Bug Fix). Pins: first differing tick named; a repin is its own owner ask.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found by its red-first run; order: after it)
- overlap scan: search_docs and a text search of todos for refill / full heal. Nothing open covers it.

## Related Docs
- docs/mechanics/01_entity_anatomy.md, docs/guidelines/intentional_divergences.md 2.114

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/out_xp_refill.json, /mnt/data2/rpg-measure/act_strip/xp_refill_repro.py

## Related Code Areas
- src/engine/apply.py:657-690, src/engine/evolution.py:121

## Assumptions / Open Questions
- Which code-read triggers the one condition covers: the plan.

## Durable state, lifecycle and clocks
- None new.

## Implementation Notes
- One condition in `ApplyPath._apply_entity_update_to_dict` (src/engine/apply.py): the first clause refills only when `evolution_level_set` is above the current level; the reward clause is unchanged (designer: no fold). Docs: Bible 01 restore line, divergence 2.259 (Bug Fix; renumbered from 2.258 because slice 0 of the M1 track took it), parity COMB-366.
- Commits: fac36f3b6 (red-first state), aa0c779a5 (fix), 49828a32e (renumber), then the REGISTRY regeneration and the close. Plan 04841d62, test plan (v5 kept) with dated amendments (B1 47 then back to 47.0 after the red-first run: the 42 was pre-strip).
- S2 (pin the exact after-fix AP hp) declined by rpg-planner, bound kept (hp rises by at most 10 + 1 and stays below max).
- The 567 data/runs entries the tests wrote in the worktree are NOT cleaned by this session: they go on the owner delete list (rpg-planner ruling 2026-12-02).
- Not done here: the own job (R1/R2 rows, its own S9) decides the merge and runs after this close; push waits for it.

## Test Summary
- Red-first on main b602b8305 (executed): refill_fix/red_first_rerun.out 43063c10 (junit f8bc3930): 21 red, 13 green, every row as pre-registered; S9 #1045 7332611445 amended 7333207822; owner #1045 7333204403 (42 to 47). The first run, red_first.out 12680996, was a STOP (B'/C' typed the pre-strip 42).
- Green chain on 49828a32 (script ba368122, HOST GO rpg-planner, no S9 by its ruling): refill_fix/green_chain_49828a32/chain_status.txt (sha256 f004fe6ba69f5d0e...): green 34 passed; mypy rc 0; code health rc 0 (the report-only duplicate rows are in files this branch does not touch); architecture 262; engine 21; tests/tools 6553 passed with ONE red, test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry (the five new docs of this ticket; fixed by regenerating docs/REGISTRY.yaml in the close commit); unit/tools 1455; docs 92; unit dirs 4667; mechanic scenarios 239; integration 258.
- The registry test is rerun alone on the close head (recorded in the PR body).
- Merge check on b520eb75 (main merged in; script 4fe67ad1; refill_fix/merge_check_b520eb75/chain_status.txt): the registry drift test 1 passed, tests/docs 92 passed, tests/unit/tools 1455 passed.
- mypy recheck on b520eb75 (mypy_recheck.sh a63b7a0b; refill_fix/mypy_recheck_b520eb75/): mypy 2.4.0 raw rc 1, 1290 error lines (same with a fresh cache); `codebase.gates.mypy_gate` rc 0, summary "0 new errors (baseline holds 1332 entries)". The earlier empty chain_mypy.out was a real pass.
- Own job (S9 #1045 7335558017; kit v4, evidence/xp-refill-ownjob-kit 2f5f1e63; 3 gate worlds s42, 5000 ticks, base 8402940ff vs fix b520eb75; refill_kit/full/reader.out sha256 30633b3b): NOT EXERCISED. ELIGIBLE 0 and refills without a level 0 on BASE and FIX in every world (R1 = 0); armed body-ticks 0, equipment updates 0, armed hits 0: nobody is armed in the gate worlds. The two arms are byte-identical (hashes 93f896460de4, e1e649f11dd7, fe6037a4dbc8); no starvation death; R2 (resting, exhaustion events 90/244/276, deaths by cause) is equal on both arms. The HARD bar (FIX refills without a level = 0) has no evidence from a gate world; its evidence is the red-first and green tests, which arm a body and run the real tick.

## Files Changed
src/engine/apply.py; tests/unit/engine/test_xp_without_a_level_does_not_refill.py; tests/mechanic_scenarios/test_xp_without_a_level_does_not_refill_through_the_real_tick.py; tests/helpers/xp_refill_scenes.py; docs/mechanics/01_entity_anatomy.md; docs/guidelines/intentional_divergences.md (2.259); docs/parity_ledger/combat_movement.yaml (COMB-366); docs/REGISTRY.yaml; this ticket and its stored artifacts; agent-monitoring shards.

## Completion Summary
Gaining XP without a level no longer refills an armed body's health and stamina: only a real level rise does, to the new maximum. Executed red-first (21 red, 13 green) and green (34 of 34), with the close set green apart from the registry drift test of this ticket's own new docs. The own job on the three gate worlds is NOT EXERCISED (no armed bodies through 5000 ticks; R1 = 0 proven by ELIGIBLE = 0 on BASE and FIX); the HARD bar rests on the tests. The mypy gate and the merge check are green on the merged head b520eb75. S2 declined by rpg-planner. The 567 data/runs entries the tests wrote and the kit trees go on the owner delete list.

## Problem
An armed body's kill restores its health and stamina to maximum whenever it gains XP, with no level-up.

## Approach
One condition: refill only on a real level rise.

## Revert Path
Revert the one condition.
