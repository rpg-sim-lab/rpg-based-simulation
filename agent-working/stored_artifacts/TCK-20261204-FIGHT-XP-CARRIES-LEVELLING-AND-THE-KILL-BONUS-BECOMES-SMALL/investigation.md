---
status: active
layer: mechanics
authority: P2
audience: agent
ticket_id: TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL
artifact_type: investigation
tags: [progression]
---

# Investigation: fight XP carries levelling, and the kill bonus becomes small

Read on main af27dfe22ad4c5093295518f0b53f8e0db5eb17e (after #1054). Plan stage only: no run was made for this file. Labels: INSPECTED = read in
source or a file; EXECUTED = from a run's output (cited by sha); ARITHMETIC = computed from inspected values.

## 1. Inputs
- Ticket: origin/rpg-planner-tickets-7 (PR #1055), agent-working/tickets/todos/TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL.md.
- Design read: .claude/handover/drafts/rpg-designer-fight-xp-carries-levelling-design-read.md, sha256 b8f5a1b44fae173e05e48c76240cfaba42f6f9103d492c1e1d8f9b223d6bce2a
  (recommends A + B; targets T1-T5; tuning rule; step 0 SKIPPABLE).
- Step 3 evidence (EXECUTED, levelling step 3, TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS): i0-i3 tabulation.out
  6a2bd2d6 / 3b6d4e5b / c0211bd4 / 0e4c6f5f, breadth_info.out i1 83b7536e / i2 c8a782d8 / i3 16329b73, under /mnt/data2/rpg-measure/levelpace/.
- Context scan: search_docs (the index is stale: it still returns the retired `evolution_level * 10` table from attribute_progression_contract.md);
  graphify (the shared graph predates step 2's combat_xp module; no node for it). Both were run; the source reads below are the evidence.

## 2. Where the grant is computed today (INSPECTED)
- **src/progression/combat_xp.py** (82 lines):
  - `_term()` builds one XpGrantTerm per opponent: opponent id/level/band, `level_factor`, `band_factor`, `base`.
  - `_grant(kind, terms)` -> `XpGrant(kind, terms, amount=_round_grant(sum(t.base * t.level_factor * t.band_factor for t in terms)))`.
  - `fight_xp(record, s)`: the first `fight_xp_max_opponents` opponents of the FightRecord (first-blow order), base `fight_xp_base`, levels and bands
    from the record's first-blow snapshot. **This is where the factor sum is formed; the cap goes here.**
  - `kill_xp(killer, victim, s)`: one term, base `kill_xp_bonus`, read at the blow.
  - `_round_grant`: half up once; at least 1 when the total is above 0; 0 when the total is 0.
- **Grant sites:** src/engine/pipeline_phases/fight_record.py:156-160 (FIGHT_XP at a close, `xp_reward=grant.amount, xp_grant=grant`, only when
  amount > 0) and src/engine/combat.py:53-57 `_kill_transfer` (KILL_REWARD, emitted even at 0 XP).
- **XpGrant / XpGrantTerm:** src/core/update_models/resources.py:13-31, frozen slotted dataclasses; `ResourceTransferIntent.xp_grant: Optional[XpGrant]`
  (:73-74). The docstring says "Per tick only, never checkpointed". `xp_grant` is read nowhere else in src (grep: the event shapers and extraction
  read `evolution_points_delta`, not the grant), so a new XpGrant field is not durable state and touches no digest, checkpoint or event payload.
- **The trace recompute:** tests/unit/engine/test_fight_record.py:215 `test_every_grant_s_terms_recompute_its_amount` asserts
  `amount == round(sum(t.base * t.level_factor * t.band_factor for t in grant.terms))`. With a cap this formula must include the cap.
- **Settings:** data/content/progression/progression_settings.yaml (fight_xp_base 25, fight_quiet_ticks 40, fight_xp_max_opponents 3, kill_xp_bonus 50,
  level/band clamps 0.25-3.0); schema src/content/schema.py:528-566 `ProgressionSettingsDefinition` (strict Fields, a `band_weight` validator, a
  `validate_clamps` model validator); dataclass and loader src/content/progression_settings.py:27-66 (no code default; a missing record raises).

## 3. A correction to the design read's revert value (ARITHMETIC)
- The design read says `fight_xp_max_factor_sum` 9.0 "restores today's behaviour". **It does not in general.** One opponent's factor is
  level_factor x band_factor, each clamped to at most 3.0, so up to 9.0 per opponent, and up to fight_xp_max_opponents (3) opponents count: today's
  largest factor sum is 3 x 3.0 x 3.0 = 27.0. A cap of 9.0 would cut a 3-opponent fight against much stronger, larger kinds.
- The plan therefore makes the cap **optional**: `null` means no cap, the exact revert whatever the clamps. Reported to rpg-planner for rpg-designer.

## 4. Who reads the kill bonus and the fight base in tests (INSPECTED; the literal list is in test_plan.md section 3)
- Step 3 moved 40 literals plus 4 extractor rows plus 2 CI/slow items for the same two keys (its ticket's Test Summary). The same files move again,
  and some move back: at kill 8 several tests no longer level a body up, so step 3's `evolution_level == 2` assertions (B (ii)) become false.
- tests/integration/pipeline/test_combat_legality_matrix.py (step 3's C1 shape) asserts the XP gained by two level-1 kills is at least 20. At kill 8
  that is 16 (ARITHMETIC: two kills x 8 x factor 1, mock bodies have no band) -> red; the threshold is a literal the owner sets.
- The defeat corpus (tests/mechanic_scenarios/test_entity_death_authority_boundary.py, seed 44 since #1054) may move again; step 3's defeat-window
  measurement showed the values shift when early fights end.

## 5. Step 3 facts the plan relies on (EXECUTED, cited)
- I1 (25/50/40): B2 8/15 (8 of the 10 crowded and frontier cells; urban 0/5), 42 first-fight level 2s pooled, fighting survivors at level 2+ 0.75 /
  0.67 / 0.51 (crowded / frontier / urban) (3b6d4e5b, 83b7536e).
- I2 (41/82): 112 first-fight level 2s (c8a782d8); I3 B3 failed (frontier s44 e30 at level 5, 1895 XP) (0e4c6f5f).
- The judged-cell set is fixed at I0: all 15 (i0/out/judged_cells.txt 9a00dace).

## 6. The frontier_extended s123 200t PROGRESSION 'S' (design read section 6)
- On #1054's branch the grade-band check fails with PROGRESSION 'S' against anchor 'B'; on main 5657dc16e (before #1054) the same test failed on
  score tolerance instead (PROGRESSION 0.7474 against 0.4241, plus COMBAT and NARRATIVE), with the grade inside the band (A/B S9 #1045 7402871489,
  EXECUTED). So main before step 3 was already red on that test for score drift; the 'S' grade is step 3's values. Now that #1054 is merged, main
  af27dfe22 carries step 3's values, so main's red on this test now includes the 'S'. The plan reads the grade at this ticket's final values and
  states it; any anchor re-pin goes to the owner.

## 7. Open points carried to the plan
- The kill tie (kill = 0.2 x base): derived or a validated pair (plan section 3).
- T1's B2 on 10 cells is a departure from step 3's 15-cell B2: an owner question (plan section 10).
- The O1-style literal ceiling and the per-round tree deletes: owner questions (plan section 10).
