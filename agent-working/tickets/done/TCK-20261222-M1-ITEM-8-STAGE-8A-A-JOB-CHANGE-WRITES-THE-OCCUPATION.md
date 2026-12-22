---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION

## Title
Item 8 stage 8a: a job change and coming of age write the occupation (the occupation writer)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 1-150; layers 3

## Request Summary
Stage 8a of M1 item 8 (TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP), from the kernel spec `docs/plans/systemic_world/m1_kernel_spec_item_8.md` section 3 point 1 and section 4 "8a". Picked for a parallel ubuntu seat under owner #1093 7933880250 (more parallel seats). rpg-planner (u24) ruled GO on 2026-12-22 (relayed to rpg-planner-ubuntu by message; recorded here and in the PR body under owner rule #1093 7921032607 B), with the constraint below.

Today `IdentityComponent.occupation` (`src/core/state.py:625`) is set only at build. A job change writes `role_set` alone (`src/engine/intent/action_intent.py:283-305`), and coming of age writes `role_set` alone (`src/systems/lifecycle_systems/lifecycle.py:298`). So a body's occupation label goes stale the first time it changes work. 8b's guild JOIN reads that label (`guild_affinity_of(entity.identity.occupation)`, `src/ai/goals/guild_join_scorer.py:27`), so a stale label sends a body to the wrong hall or to none.

## Scope
1. `IdentityUpdate.occupation_set: Optional[str] = None` (`src/core/updates.py`, typed, appended last), applied by `IdentityPatch` (`src/engine/patches.py`, next to `role_set` at about :221). Add it everywhere an `IdentityUpdate` field must be listed: merge, replay form, worker codec and checkpoint. Find these by grepping for an existing field such as `class_id_set`, and record the list.
2. CHANGE_OCCUPATION (`src/engine/intent/action_intent.py:283-305`) writes `occupation_set` with the destination's content role id (a `roles.yaml` id, never an EntityRole name). `role_set` is still written, and it follows from that role's declared `legacy_engine_role`, in one direction only (spec point 1).
3. Coming of age writes `occupation_set` the same way at its write site (`src/systems/lifecycle_systems/lifecycle.py:298`).
4. Tests:
- a job change and coming of age each set both fields;
- `role_set` equals the declared legacy role of the written occupation;
- a destination with no content role writes neither field and fails as the branch fails today;
- the new field round-trips through replay form, the worker codec and the checkpoint;
- determinism suite and digest pins.
5. Bible ch01/ch04 and the parity row for the occupation writer, plus an intentional-divergences entry if the measured behaviour moves (next free number on main at commit time).

## Out of Scope
- **Removing any read.** `src/ai/coming_of_age.py` and `src/ai/goals/occupation_change_scorer.py` are item 6 rows R3-18 and R3-17, which stay on u24 ("8a writes; item 6 removes reads", rpg-planner 2026-12-22). 8a adds the writer only. Where the write must be wired through those files, add the write and leave every `role` read in place.
- The adventuring candidate, leaving adventuring and the death readers: those are stage 8c, which merges after R3 (#634 7738824590).
- Town owner and treasury: stage 8d.
- Deletions: stage 8e.
- Lane A files: `src/engine/tactical.py`, `src/engine/power_judgement.py`, `src/engine/body_verdicts.py`, `src/domains/combat_engagement/*`.
- R3b's files: TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED.

## Acceptance Criteria
- [x] Base: branch from this ticket branch and merge `rpg-ubuntu-item8-stage-8b-guild-membership` first, or rebase on main once 8b merges. 8b's JOIN reads the occupation, and both change `src/core/updates.py` (different hunks).
- [x] Every CHANGE_OCCUPATION success and every coming-of-age assignment writes `occupation_set` from a content role id. A static check or test shows no `occupation_set` built from an EntityRole name.
- [x] `role_set` is still written, and equals the written role's `legacy_engine_role`.
- [x] No role read is removed from `coming_of_age.py` or `occupation_change_scorer.py` (the diff shows additions only in those two files, or no change). Done: `coming_of_age.py` unchanged; `occupation_change_scorer.py` changes one comment only.
- [x] The new field passes the merge, replay form, worker codec and checkpoint tests. The determinism suite and digest pins pass, or each moved pin is re-pinned with its cause line.
- [x] Ceilings reported, with no raise unless a retiring ticket is named (#715 6785100551). The access-audit declarations are updated if the patch apply path changes.
- [x] Behaviour kit before the PR, after the lead grants the host slot. Done: the full floor ran on the head before #1203 merged (15 of 15 pairs equal); on the merged head, seed 42 in 3 worlds plus the state comparison and SimQ, which rpg-planner accepted in place of a second floor:
  - D76 floor (frontier_living_world, urban_political, crowded_frontier; seeds 42-46; 5000t; audit_mode; PYTHONHASHSEED=0; seed-42 base-vs-base check);
  - CONTROL = the base it last merged;
  - G1 counted as the spec defines it;
  - any SimQ cell that moves is re-pinned only for treatment-minus-CONTROL, with attribution;
  - the kit lives on `evidence/8a-<scope>-kit`, never in the PR.
- [x] Parity row, Bible line and divergence entry as in Scope 5. The PR body lists the @slow tests run and the tickets filed (#1093 7709730784, 7887341564).

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (item 8 parent)
- TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (8b; this stage's base)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (item 6; R3-17, R3-18 and the 8a-tied rows R3-08/10-13/16-21 and U-05..08 follow this stage)
- TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED (no file overlap)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md (section 3 point 1; section 4 8a; section 5 G1)
- docs/world_rules/foundations/identity.md (ID-02)
- docs/mechanics/04_strategic_cognition.md section 9 (coming of age)
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- evidence/item8-rule-text-inputs (accepted-v2 rule text, sha256 3bd182b9)

## Related Code Areas
- src/core/updates.py (IdentityUpdate)
- src/engine/patches.py (IdentityPatch.apply)
- src/engine/intent/action_intent.py:283-305 (CHANGE_OCCUPATION)
- src/systems/lifecycle_systems/lifecycle.py:298 (coming-of-age write site)
- src/ai/coming_of_age.py, src/ai/goals/occupation_change_scorer.py (choosers; reads stay)
- src/core/state.py:625 (IdentityComponent.occupation)
- src/content/resolver.py:379, :529 (legacy_engine_role)

## Assumptions / Open Questions
- The spec's file list names `coming_of_age.py`, but the coming-of-age write happens at `lifecycle.py:298`, and `coming_of_age.py` only chooses. Write at the write site. If the chooser returns an EntityRole rather than a content id, map it through the catalog at the write site and record the mapping. Never match an id in code; if no catalog mapping exists, stop and ask rpg-planner-ubuntu.
- CHANGE_OCCUPATION's `target_id` today carries `role_<int>`. If a content id cannot be derived from it without a name match, stop and ask rpg-planner-ubuntu before changing the intent shape.

## Durable state, lifecycle and clocks
`IdentityComponent.occupation` already exists, is serialized (`state.py:645`) and is set at build. 8a adds the typed update path that changes it during a run, applied only through `IdentityPatch`. It has no clock and no expiry; it changes only on a job change or coming of age.

## Problem
A body's occupation label is written once, at build. Changing work later updates only the legacy role number, so anything that reads the occupation (8b's guild join today, and 8c and item 6 later) sees the old job.

## Approach
Add `occupation_set` to `IdentityUpdate` and apply it in `IdentityPatch`. Have the two existing job writers (CHANGE_OCCUPATION and the coming-of-age write) set it from the content role id, and derive `role_set` from that role's declared legacy role. Remove no reads.

## Revert Path
Revert the PR. The new field defaults to None, so the old update and checkpoint shapes still load.

## Implementation Notes
- 2026-12-22: base merged (8b head 4ae02ff06, merge commit eb066f923). 
- STOPPED on the open question about CHANGE_OCCUPATION's target: the legacy role number maps to several content roles, so no content id can be derived from it. Asked rpg-planner-ubuntu. Detail and options: staging investigation.md, "Blocking question".

- Plan step 1 done (allowed ahead of the ruling by rpg-planner-ubuntu, 2026-12-22): the field, `is_noop`, `merge`, `IdentityPatch.apply`. The two methods went over their complexity ceilings, so the repeated set-or-keep test moved into `_overwrite_changes` and `_set_or_stored`; no ceiling changed. No writer sets the field yet.
- The two helpers are behaviour-identical to the per-field ifs they replace: `IdentityUpdate._overwrite_changes` (updates.py) covers role, faction, craft target, evolution level, life stage, class, unspent_ap_set and occupation in `merge`; `_set_or_stored` (patches.py) covers the same fields except unspent_ap_set in `IdentityPatch.apply`. The unspent_ap_set/delta branch in `apply` is untouched. Basis: reading, reviewed by rpg-planner-ubuntu 2026-12-22 on f0c1d8831, plus the scoped tests; no before/after run was made.
- The K3 census question and the role-id question are both with rpg-planner (u24). K3 stays red and unedited until the answer is relayed.

### Rulings (rpg-planner on u24, 2026-12-22, relayed by rpg-planner-ubuntu), word for word
1. ROLE ID WRITTEN: option A, a content flag.
- Add an optional bool to RoleDefinition (src/content/schema.py), default false. Suggested name: `open_job`, meaning "a body may take this occupation during a run".
- Set it true in data/content/social/roles.yaml on exactly `shopkeeper`, `worker` and `guard`.
- `guard` is right: a job change already writes role_set=GUARD today, so 8a only makes the label agree with it. The other GUARD-legacy rows (scout, ranger, guardian) are specialised builds and stay false.
- The writer finds the row by flag plus `legacy_engine_role`, through the warmed catalog, the same way 8b's guild_affinity_of does. No role id literal in src.
- Add a content validation issue when two flagged rows share one legacy_engine_role, like CAT-REL-020. Never pick the first match.
- Use one shared helper for both write sites (action_intent.py CHANGE_OCCUPATION and lifecycle.py coming of age). The `role_<int>` target shape stays.
- No flagged row for the destination: CHANGE_OCCUPATION writes neither field and returns its existing failed-requirements result with its own reason. Coming of age writes neither field.
- Only the two identity fields change. No stats, inventory or cognition profile is applied from the new role.
- B is refused because it changes the choosers, which are item 6 rows on u24. C is refused because file order would decide.

2. party_composition.py infer_party_role: ACCEPTED as an expected effect. Do not edit the reader.
- It already asks for the body's current work, and today it reads a stale or empty label. The step-3 record in TCK-20261109-M1-KIND-ALWAYS-MEANS-SPECIES-AND-OCCUPATION-IS-ITS-OWN-FIELD line 314 names this same gap: a newborn worker stopped counting as SUPPORT.
- State it in the divergence entry and in the PR body under Behaviour change. In the kit, report base vs head for party formations and for composition_score at formation.
- Its name list has no `shopkeeper`, so citizen -> shopkeeper moves from SUPPORT to the trait fallback. Do not add the name. File a P3 ticket in the 8a PR: the party role should come from a declared role property, not an id list (item 6 family).
- Add a test for a CITIZEN-legacy specialist (healer or priest) that changes job: its label must follow the new job. That is intended.

3. K3 allowlist in tests/unit/core/test_occupation_field.py: YES, add src/engine/patches.py, with a comment that it carries the value on apply and decides nothing. No other new reader without asking me.

### Steps 2 to 5 (2026-12-22)
- Built as plan.md says. The rulings were copied here and plan.md was updated after the code was written, not before as asked; the code was then checked against the rulings.
- The CHANGE_OCCUPATION branch moved out of `ActionIntentAdapter.execute` into `_change_occupation`, and it now uses the existing `_refuse`.
- Filed: TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST (P3).
- Decided by rpg-planner-ubuntu (2026-12-22): `open_job_of` is bound under `entity_role` (its verdict and date unchanged), and scope_files goes 438 to 439. unbound_files stays 285 and candidates 67, from the check. Recount after the main merge.

## Test Summary
- Result: on the merged head the wide non-slow suites, mechanic_scenarios with @slow and the named @slow files pass, except the reds listed in Review notes, none traced to 8a. The staged job-change scenario passes, and fails when the writer is disabled.
- Full runs: one job change (urban_political seed 42, tick 3030); over 5000 ticks base and head differ in two saved values, that body's label and one group's composition score. SimQ: 891 of 891 rows equal.
- Known gap: when the job change happened 5 of 31 people were alive, the body is a newborn child (a bug on main, filed), and no SimQ run is long enough to reach it; reach in a populated town is not measured.
- Step 1: new tests/unit/core/test_occupation_update.py. Scoped run (core, component patches, progression, strategic, architecture, not slow): 1324 passed, 1 failed. Determinism and occupation reachability: 72 passed.
- K3 closed: `src/engine/patches.py` is on the allowlist by the ruling, and nothing else was added.
- Steps 2 to 5: new tests/unit/content/test_open_job.py (19). Scoped runs, not slow, one process at a time: content+core 894, engine 2276, progression+strategic+social+ai 1963, domains+observability 2596, world+worldassembly+worldbuilding+entities 1433, architecture+static 617, integration strategic+worldassembly 129, kernel+determinism+parity 152, mechanism set in tests/unit/tools 284.
- Two failures in tests/unit/observability/test_phase9_mining.py were DuckDB out-of-memory errors in the long run; the file passes alone (12 passed).
- One known red: tests/unit/kernel/test_live_signal_golden.py fails the same way on the base without 8a (eb066f923). 8b's later commit 4b66f420b re-records the golden for its new phase; the comparison of this tree's recording with that file is in the report to the planner. It clears with the main merge.
- tests/mechanic_scenarios including @slow at 8c92d86f7: 244 passed, 2 xfailed, 1 xpassed, 1 warning in 251.82s (0:04:11)
- the 1 xpassed is `test_hunting_kill_to_meat.py::test_a_kill_leads_to_the_meal_at_the_same_hunger_the_hunt_starts_at` (`strict=False`, timing-dependent, owner #1093 7696934760, TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION); it also xpasses on the base tree eb066f923, so it is not from this change
- 2026-12-22, main d0cbc87de merged (#1206), merge commit 9411886bd; every file 8a did not change is main's copy. Scoped groups after the merge: kernel 141, content+core 899, engine 2276 (3 skipped), progression+strategic+social+ai 1963, domains+observability 2596 with the same two DuckDB out-of-memory failures as before (they pass alone), world groups 1433, integration strategic+worldassembly 129.
- mypy's CI gate flagged `_with_first_job` (`ent_upd.identity` may be None). The first fix (5a13f7e0c) hid the writer from `test_role_set_identity_patch_only_guard.py`, which went red; the helper now merges a plain `IdentityUpdate(role_set=..., occupation_set=...)`. After it: mypy gate rc 0, and lifecycle tests + tests/architecture + tests/static 1020 passed, 1 skipped.
- The docstring of `tests/architecture/test_role_set_identity_patch_only_guard.py` now describes the writer in lifecycle.py as it is (docstring only, patterns and allowlists unchanged; testing-planner OK 2026-12-22, relayed by rpg-planner-ubuntu). Name it in the PR body.
- For the PR body's test list: the two `tests/unit/observability/test_phase9_mining.py` failures are memory pressure in the long run (same two before the merge, pass alone), accepted by rpg-planner-ubuntu.
- New scenario test through the real Kernel: tests/mechanic_scenarios/test_job_taken_during_a_run_writes_the_occupation.py (result below).
- Behaviour kit, full floor (base d0cbc87de, head 3e8e9aec3, kit 9b05ecd7e, params 30063756e73f; 3 worlds, seeds 42-46, 5000 ticks): PASS, kit_rc 0, 33 of 33 cells, 3h03:48, peak 345,256 kB. All 15 base/head pairs are equal in every compared field (final digest, all 50 sampled hashes, party formations). The 3 seed-42 twins equal base and head. The writer never fired: 0 job changes and 0 comings of age in all 15 base and all 15 head cells. So the run shows that 8a changes nothing where nobody changes job; it does not exercise the writer. The 0 counts rest on the spy being live, which the staged check below shows.
- All 33 cells come from one fresh run (started 15:20 on 12-22). An earlier run of the same kit stopped at 15:17 with rc 9 (free memory under the 3,500 MB gate, a doc-ai job on the host) after 9 passing base cells, and that kit could not resume. It is used only as a repeat check: its 9 base cells equal the fresh run's, whole json. rpg-planner ruled that the fresh run counts as the floor (2026-12-22, relayed by rpg-planner-ubuntu).
- Scenario through the real Kernel at e5d27ff14: 4 passed; the registry completeness check: 14 passed. With the writer disabled by an uncommitted pytest plugin: 3 failed on the label, 1 passed (the taken-job control). Quoted: `assert (4, 'citizen') == (<EntityRole.... 4>, 'worker')`; `assert (5, 'citizen') == (<EntityRole....: 5>, 'guard')`; `assert (5 in (...) and None == 'guard')`; `writer disabled; write sites reached: [('coming of age', 1), ('job change', 2)]`.
- Spy `occupation_and_party` is live: on the staged scenes it counts 1 job change (tick 30, citizen to guard) and 1 coming of age (tick 3, no label to guard), label_written True with the writer and False without it.
- Wide tests on the merged head e5d27ff14 (one process at a time, 66 minutes plus reruns; filter "not slow and not extra_slow" except where said), passed counts: scenarios with @slow 248 (2 xfailed, 1 xpassed); engine 2300; kernel+content+core 1037; domains group 5983 (without the two DuckDB files below); rest of unit 2379 (2 failed, below); unit/tools+determinism+SimQ+corpus 2326; architecture+static 621; integration 243 + 182 + 766 (2 xfailed); named tests/tools files 202; the nine named @slow files 20 (1 xfailed). mypy gate rc 0, import contracts 17 kept and 0 broken, code health OK (its 4 new or worse rows are report-only duplicate-block rows in src/observability files 8a does not touch).
- Reds in that run, none traced to 8a: (1) the domains group crashed twice inside DuckDB, first with a segmentation fault in test_duckdb_query_service.py, then with an abort in test_phase9_mining.py. Without both files the group passes, and each file passes alone (3 and 12). The cause of the crashes was not looked into. (2) test_engine_manager.py::test_stats_counters_non_decreasing_across_ticks timed out on a poll once and passes alone. (3) test_benchmark_record.py::test_a_blocking_identity_difference_is_inconclusive_and_names_the_field[runtime-change2-identity.runtime.hardware_class] fails on this host because the case changes the class to the one the host already has (explained by rpg-planner-ubuntu; not run on the base by this seat).
- Seed-42 kit after #1203 (base a166462ad, head e5d27ff14, kit c0cc7321d, 3 worlds, 5000 ticks; 20:19 to 21:28 on 12-22, 1:08:45, peak 268,428 kB): kit_rc 0, 9 of 9 cells, 3 twins equal to the head. NOT accepted as agreed (3 equal pairs and 0 job changes). crowded_frontier and frontier_living_world are equal on the final digest and all 50 sampled hashes, with 0 job changes. urban_political differs: base e85c23d462fd6a33, head 6e891db628a975ed; samples are equal to tick 3000 and differ in all 20 from tick 3100. The writer fired there: at tick 3030 body 31 goes from CITIZEN to WORKER in both arms, and only the head writes the label (none to `worker`). After that, 3 of 84 formations differ (ticks 3156, 3261, 3362), each with one relabelled member read as SUPPORT instead of DPS; in the first the composition score falls from 0.4966 to 0.3466. Groups, ticks and sizes of the formations are the same. The digest covers the label, so the hashes alone do not show whether anything else changed. Stopped; the ruling was rpg-planner's: accept by a state comparison (below).
- 2026-12-22, main a166462ad merged (#1203): two text conflicts. The divergence moved from 2.281 to 2.282 (2.281 is #1203's; check the number again at the final merge), and `scope_files` in test_mechanism_registry_completeness_check.py is 440 (438 plus one file from each side, from the check's own output). 8a's src and data patch is line for line the same before and after the merge. The tuning-literal check reports no problem. The tests after this merge are the "Wide tests on the merged head" bullet above.
- State comparison, urban_political seed 42, 5000 ticks (base a166462ad twice, head e5d27ff14; 21:33 to 22:05 on 12-22, exit 0; the acceptance rpg-planner set instead of a 3-world floor). Each run equals its kit cell (50 of 50 samples and the final digest). The two base runs are identical in every part over 5,000 tracked ticks. Base and head are identical to tick 3029; after it two values differ:
  - `identity.occupation` of body 31 from tick 3030, none to `worker`: set at src/engine/intent/action_intent.py:87, committed at src/engine/patches.py:235.
  - `composition_score` of group 10081 (bodies 12 and 31) from tick 3156, 0.4966 to 0.3466: label read at src/systems/social_systems/party_composition.py:53, distinct roles counted at :84-85, stored at src/systems/world_systems/groups.py:395. Two roles become one, so 0.6 * 1/4 = 0.15 less.
  - The other two formations the spy lists (10082 at 3261, 10083 at 3362; bodies 11 and 31) go from DPS + TANK to SUPPORT + TANK: still two distinct roles, so the score stays 0.4728 and no state differs.
  - The score's only later reader is party_lifecycle.py:163: both values round to +1, and none of the three groups has a grievance.
  - Deaths by kind, cause, tick and id, births, removals, gold and hunger totals are identical.
- Route check from the same saved digests: body 31 enters the state at tick 2911 (a newborn), always with 30 non-MONSTER bodies ahead of it in state order, in both arms. So it is never among the 8 candidates of src/domains/adventure/generator.py:140, and that caller never read its label. Accepted routes are equal in both arms, but this is weak: 3 in the whole run, all by one body, none after tick 3030. Options that lost or were refused are not recorded.
- Limit: 5 of 31 bodies were alive at tick 3030 (11, 12, 16, 27, 31), 4 at 3156 and 3261, 3 at 3362, 1 from 3685. The deaths are the same on base. The comparison is exact but says little about reach in a populated town.
- The one job change is a newborn's: body 31 has birth_tick 2910 and life_stage CHILD, and takes the job at age 119 ticks, in both arms. That is a bug on main (TCK-20261222-A-NEWBORN-CHILD-TAKES-A-JOB-AND-NEVER-COMES-OF-AGE-INTO-ONE; `OccupationChangeGoalScorer` never reads life_stage), not 8a's; 8a only records the change. Once it is fixed, no job change is left in these seed-42 worlds, and only the staged scenario shows the writer.
- The first-8 candidate list itself is filed as TCK-20261222-A-BODY-WEIGHS-A-PARTY-WITH-THE-FIRST-EIGHT-BODIES-OF-THE-WORLD-DEAD-OR-UNKNOWN.
- rpg-planner accepted 8a on 2026-12-22 on this comparison, pending only the SimQ pass (relayed by rpg-planner-ubuntu).
- 2026-12-22, main 8858107a3 merged: no conflicts. Main brings no src, data or config change over cfef502b2 (the SimQ comparison base) or over a166462ad, and 8a's src and data patch is line for line the same. Pins from the check's own output: scope_files 440, unbound_files 284, candidates 67, wired 19. The divergence stays 2.282 (main's last is 2.281; the unmerged branches R3b, 8d and the town council also use 2.282, so whoever merges later renumbers). Import contracts: 17 kept, 0 broken.
- At b0b263d1f (after the merge), one at a time: registry completeness 14 passed, staged job-change scenario 4 passed, role-write guard 2 passed.
- SimQ check, simq-nightly.yml dispatch run 51091921161 at b0b263d1f against scheduled run 51083178143 at cfef502b2: 891 of 891 rows equal in every field (472 ok, 419 no-data; 81 keys). Limit: the longest key is 2000 ticks, so no SimQ run reaches the job change at tick 3030.

## Files Changed
src/core/updates.py, src/engine/patches.py, src/content/open_job.py (new), src/content/schema.py, src/content/validator.py, src/engine/intent/action_intent.py, src/systems/lifecycle_systems/lifecycle.py, data/content/social/roles.yaml, registries/mechanisms.yaml, docs (Bible ch01 and ch04, parity STRAT-375, divergence 2.282, mechanism verification view), tests (test_open_job.py and test_occupation_update.py new, test_occupation_field.py, test_mechanism_registry_completeness_check.py).

## Completion Summary
- A job change and coming of age now write the occupation label together with the role, through the typed identity update. No role read is removed. A small behaviour change: the party role follows the new label.
- In the full runs on the merged head one body in one of three worlds changed job, a newborn child (a bug already on main, filed). Over 5000 ticks only its label and one two-person group's composition score differ from base.
- Accepted by rpg-planner on 2026-12-22 on the state comparison, the route check and SimQ (891 of 891 rows equal).
- Filed: TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST, TCK-20261222-A-NEWBORN-CHILD-TAKES-A-JOB-AND-NEVER-COMES-OF-AGE-INTO-ONE, TCK-20261222-A-BODY-WEIGHS-A-PARTY-WITH-THE-FIRST-EIGHT-BODIES-OF-THE-WORLD-DEAD-OR-UNKNOWN, and the DuckDB crash ticket (same folder).
