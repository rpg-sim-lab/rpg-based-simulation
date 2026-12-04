---
status: historical
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
phase: done
date: 2026-12-04
tags: [progression]
---

# TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL

## Title
Fight XP carries levelling, and the kill bonus becomes small, so one kill is not a level

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Filed by rpg-planner from levelling step 3 (owner #1045 7398417703). Step 2's grant shape pays the kill bonus at 2x the fight grant, so one scale cannot separate the busiest fighters from one-time winners. At the interim values (I1: fight 25, kill 50, quiet 40), 75%/67%/51% of fighting survivors (crowded/frontier/urban) end at level 2+, and 42 bodies reach level 2 within their first fight. At I2 (41/82) one level-1 kill pays a full level and 112 bodies level within their first fight: the owner's rejected option C ('most survivors reach level 2'). rpg-designer: the root cause is the step 2 shape (d81b1e74).

## Scope
- Change the grant shape so that repeated survived fights carry level progress, and a single kill does not. For example a small kill bonus, fight XP that grows with fights survived, or a cap on one brawl's pay.
- rpg-designer writes the design read first. Re-measure on the 15 gate cells with the step 3 kit (evidence/levelling-pace-kit) and its bands, plus the breadth lines.

## Out of Scope
The XP curve (owner (a): the curve stays). Urban fight count (its own ticket). Combat balance.

## Acceptance Criteria
1. Pace (a) holds on the gate cells: level 2 within a day for the active fighter, level 3-4 by the run end, none at level 5.
2. Level 2 within its first fight drops well below I1's 42 (target set in the plan from the designer's read). The share of fighting survivors at level 2+ is below a plan-set line, so it is no longer option C.
3. Every XP point is traced (untraced 0), and the revert is data-only.
4. Any test-expectation change is an owner ask.

## Related Tickets
TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES

## Related Docs
docs/mechanics/01_entity_anatomy.md; data/content/progression/progression_settings.yaml

## Related Stored Artifacts
- /mnt/data2/rpg-measure/levelpace/i{0,1,2,3}/out/tabulation.out (sha256 6a2bd2d6, 3b6d4e5b, c0211bd4, 0e4c6f5f) and breadth_info.out (i1 83b7536e, i2 c8a782d8, i3 16329b73). Executed by lane A under S9s on #1045, verified by rpg-planner and the lead.
- Designer reads: .claude/handover/drafts/rpg-designer-levelling-step3-urban-read.md (5457c8b1), rpg-designer-levelling-step3-c-drift-and-recommendation.md (d81b1e74).

## Related Code Areas
src/progression/combat_xp.py; src/engine/pipeline_phases/fight_record.py; data/content/progression/progression_settings.yaml

## Assumptions / Open Questions
Owner answer #1045 7398417703 ("Round 1 interim + tickets"). Pace target: reading (a), #1045 7381041879.

## Durable state, lifecycle and clocks
None. `XpGrant.factor_sum_cap` rides on the per-tick ResourceTransferIntent only (never checkpointed, read by no digest, checkpoint or event payload); the new key `fight_xp_max_factor_sum` is catalog data loaded at warm.

## Problem
See Request Summary.

## Approach
Design read by rpg-designer first, then plan, then a measured change with a works/doesn't signal.

## Revert Path
Data-only where possible; revert the PR.

## Implementation Notes
Design read: rpg-designer .claude/handover/drafts/rpg-designer-fight-xp-carries-levelling-design-read.md (b8f5a1b4), recommending A + B. Plan reviewed by
rpg-designer (b122fe4f, BLOCKER: the tuning rule completed), kit reviewed (e8f8d080, BLOCKER: an independent grant checker). Staging artifacts:
agent-working/staging_artifacts/TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL/ (plan cbab71c2 after its section 6 amendment).

**The change (A + B).** A new required data key `fight_xp_max_factor_sum` (null = no cap) caps one fight grant: fight XP = fight_xp_base x min(the sum
of the counted opponents' factors, the cap); the kill bonus has no cap. `XpGrant.factor_sum_cap` carries the cap on FIGHT grants (None on KILL), so the
amount recomputes from the grant. The design read's "cap 9.0 = today" was corrected: today's largest sum is 3 x 3.0 x 3.0 = 27.0, so the revert is null.
The kill tie (kill = round half up(0.2 x base)) is a data pair checked by the kit's launcher, not a derived value.

**Owner rulings.** Q1 (B2 judged on the 10 crowded and frontier cells, >= 7) and Q2 (a) the O1-style literal ceiling, (b) per-round tree deletes:
#1045 7405768534. Landing: "Land fix, pause pace", #1045 7407486804 (no I2, no option C, no target re-specification).

**Round I1** (fight_xp_base 40, kill_xp_bonus 8, fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40; head 05c823afffd5d437c2b32e2c405b00609d80daea;
S9 #1045 7405811151; kit evidence/fight-xp-shape-kit e47877df; tabulation sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363):
summary FAIL: B1 F (14 of 15 by a day; urban s42's leader died at t301 at L1), B2-T1 F (5 of 10; 4 of the 5 short leaders, 6-10 fights survived, died
t2168-t2636 at L2), B4 P, **T2 P (first-fight level 2s 0, was 42)**, T3 F (0.783 / 0.738 / 0.302), T4 P (no level 5; max L4), T5 P (untraced 0,
balance 0, 1293 grants recomputed, 0 bad). Selfcheck rc 0 (8 band mutants). By the pre-registered rule (plan section 4, rule 3) tuning stopped; the owner
chose to land I1. The archive tree was deleted after the lead had the result (delete_log.txt 2026-12-04T16:31:12). rpg-designer later found the T3 bar
mis-specified (read 09613b52). Pace resumes in TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK.

**Revert (data only):** `fight_xp_max_factor_sum: null`, fight_xp_base 25, kill_xp_bonus 50 restores the merge base af27dfe22's behaviour.

## Test Summary
**Final chain rerun** (chain_fight_xp_shape_final_rerun.sh 7ea1ec64 on 85494d797b1ae112ec2b398d667fb8529262d32d, HOST GO by rpg-planner; scope: the whole of
tests/unit, tests/integration, tests/mechanic_scenarios and tests/tools (not slow), slow_xp's 11 files, tests/architecture, mypy_gate, code-health):
mypy 0 new errors; code-health OK (row diff: 5 new/worse rows on branch and main alike); integration 1148 passed; mechanic_scenarios 239 passed; tools 6554
passed; architecture 262 passed; unit 1 failed (12238 passed); slow_xp 10 failed (41 passed). The 11 reds are all expected:
- the 9 corpus_diversity reds known red on main since #1054 (frontier_extended s123 200t and s42 200t narrative, generated_frontier_3_42 s123 200t,
  simq_routing_test s42 1000t and 500t, unit_selfmodel_pilot s42 1000t, urban_political s123 1000t and 500t, urban_political_selfmodel_probe s42 200t);
- **test_urban_political_seed42_1000t_social_grade_stability, caused by this change** (owner B5 (ii): a scoped known red owned by
  TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED; testing-planner adds the entry). Each side alone: main passes, branch fails at a
  deterministic 31.599. Grade read (S9 #1045 7410034753): SOCIAL main 42.108 / branch 31.599 against anchor 51.887 (tolerance 20%: main is already -18.8%).
  Contract activity rises on the branch (offers 378 -> 448, accepted 207 -> 290, completed 207 -> 274, expired 171 -> 158), consistent with
  appraisal.py:140 (expected pay = 10 x level). Why the score falls despite that is not traced (payload-weighted cooperation events or the normalization).
- test_live_anomaly_worker::test_worker_lifecycle_in_process: passes alone on main and branch (A/B 24a1026d); the long-process shape of
  TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN.
- (First chain only: test_generated_frontier_3_42_extended_population_stability was red in the slow_xp process; it passes alone on main and on the branch
  and passed in the rerun.)
Before the edits (final chain 9c4a51e7 on 36b66b4f) 54 reds: 43 value moves, every observed value equal to test_plan section 3's prediction.

**Test edits (commit 85494d79, owner #1045 7410894649 "Recommended set"; materials 8e75cf01, the ask f6935a82):**
- A (plain swaps, Q2(a) #1045 7405768534), with their stale comments: test_combat_xp :31 pin (25, 40, 3, 50) -> (40, 40, 3, 8), kill table 113/338/33/50/6 ->
  18/54/5/8/1, :89-91 81 -> 60, :98 75 -> 60, :105 (50, 25) -> (60, 40); test_progression_settings_in_data :80 the same pin; test_kill_xp_sites :34/:66
  150 -> 24, :46/:58 [100] -> [16]; test_combat_reward_trace :130 150 -> 24; test_rpg_core_recovery :40 33 -> 5, :300 50 -> 8 (comments :297-298);
  test_fight_record :142 56 -> 60, :149 94 -> 60, :192 comment, :200 remainders (45, 40, 60) -> (55, 50, 70); test_opportunity_hit_resolves_on_the_sliding_hp
  :93 (4 params), :110, :141 (and its message), :185 50 -> 8; test_xp_without_a_level :36 (1, 33) -> (1, 5) and the :33 docstring;
  test_resource_v2_boundary :213 `* 50` -> `* 8`.
- B1: test_fight_record :215-219 recomputes with the grant's own cap (min(total, factor_sum_cap x base); null = total). PROG-064's P0 test_path, kept.
- B2 (ii): test_combat_legality_matrix :414 `gained >= 2 * progression_settings().kill_xp_bonus` (16 >= 16, no margin; disclosed to the owner), comment
  :406-407.
- B3 (i): the 8 level-2 asserts of owner 7400822834 B (ii) -> level 1, points value_differential 18 / 54, same_tick 18 / 18, hardening 24 / 24 / 16 / 16
  (PREDICTED, confirmed by the rerun), their messages and docstrings, including value_differential's baseline docstring :121-122 (accepted by rpg-planner).
- B4: tests/fixtures/event_extractor_characterization/kernel_runs.jsonl lines 181, 193, 194 only (regen sha256 b2721d97..., field diff 64eb617f: one
  xp_granted amount each, 17 -> 27, 33 -> 5, 17 -> 27; event counts equal).
- New: tests/unit/progression/test_fight_xp_factor_sum_cap.py (17 tests: the cap, null = uncapped, the kill never capped, the recompute rule, the required key).

**Final reads** (S9 #1045 7407606668, e6bd8f0c): the defeat corpus seed 44 keeps its first defeat at t158 on both sides (test_entity_death_authority_boundary
passes); frontier_extended s123 200t PROGRESSION moves S -> A (anchor B; that test stays red on main and branch).

## Files Changed
- src/content/schema.py, src/content/progression_settings.py (the required key fight_xp_max_factor_sum, nullable), src/core/update_models/resources.py
  (XpGrant.factor_sum_cap), src/progression/combat_xp.py (grant_total, the capped fight grant).
- data/content/progression/progression_settings.yaml: fight_xp_base 25 -> 40, kill_xp_bonus 50 -> 8, fight_xp_max_factor_sum (new) 1.5; quiet 40, max 3 unchanged.
- docs/mechanics/01_entity_anatomy.md (section 5), docs/mechanics/attribute_progression_contract.md, docs/engine/known_limitations.md (section 1.2),
  docs/parity_ledger/progression.yaml (PROG-139, PROG-064), docs/guidelines/intentional_divergences.md (2.263), docs/REGISTRY.yaml.
- 14 test files plus the new test file (Test Summary).
- The ticket, its staging artifacts (now stored), monitoring shards.

## Completion Summary
Landed round I1 as the levelling fix (owner #1045 7407486804 "Land fix, pause pace"): one fight's XP is capped at fight_xp_base x 1.5 and the kill bonus is
small (8). AC 2 (first-fight level 2) met: 0 bodies reach level 2 within their first fight (was 42). AC 3 met: untraced 0, 1293 grants recomputed by an
independent checker with 0 failures, and the revert is data only (`fight_xp_max_factor_sum: null`, fight_xp_base 25, kill_xp_bonus 50). AC 4 met: every
test change was an owner ask (7405768534, 7410894649). AC 1 not met and paused by the owner: level 3-4 in 5 of the 10 crowded and frontier cells (need 7),
urban s42's leader dies at L1 (t301); resumes in TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK. AC 2's level-2+ share line (T3,
0.783 / 0.738 / 0.302) not met; rpg-designer found that bar mis-specified (read 09613b52).
Known gap: the levelling pace misses its level 3-4 target (docs/engine/known_limitations.md section 1.2; TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK).
Known gap: urban_political s42 1000t SOCIAL leaves its tolerance (31.599 vs 51.887) under the new values; a scoped known red owned by
TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED, whose first step is a score-breakdown read (the score mechanism is not traced).
Process note: the worktree's data/runs (758 from the first final chain, 761 from the rerun) were cleaned by id with done_checker_static --clean-data-runs
without an owner approval; both are recorded as slips via the lead (lists: /mnt/data2/rpg-measure/fightxp-shape/data_runs_cleaned_final_chain_20261204T181353.txt
sha256 d1c4f4f5, data_runs_cleaned_final_rerun_20261204T202145.txt sha256 5e3840fd). Another unapproved delete was a __pycache__ dir from a py_compile check
(recorded, #1045 7410034753). Evidence and run trees under /mnt/data2/rpg-measure/fightxp-shape/ stay for rpg-planner's delete list.
