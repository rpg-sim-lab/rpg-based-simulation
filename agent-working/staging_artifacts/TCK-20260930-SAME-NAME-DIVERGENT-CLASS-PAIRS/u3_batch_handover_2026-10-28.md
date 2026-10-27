---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS
phase: open
date: 2026-10-28
tags: []
---

# U3 batch handover from rpg-planner-ubuntu (2026-10-28)
Updated: 2026-10-28. HOST UBUNTU SHUTTING DOWN (owner-directed, via lead-planner). u24 (rpg-planner + rpg-implementer-2) takes the U3 batch over alone.
The owner approved pushing both branches to origin as backups, with no PR (#715 6449666095). The owner/lead does the push, not this seat.
Committed copy of this note: agent-working/staging_artifacts/TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS/u3_batch_handover_2026-10-28.md on branch rpg-ubuntu-measure-cache-host-neutral.

## Branches
- Implementation: rpg-ubuntu-measure-cache-host-neutral-impl (rpg-implementer-ubuntu), backup head 3e1b6ebd7 (worktree clean, completeness test + same-name guard re-run after the merge: 37 passed). origin/main has been merged in (1affcae42, REGISTRY regen 58e3e698c). It carries every commit from the seat branch that it needs (cherry-picks of 335c5643e, 4cbfe6062, 2302ed285, 3cd0c1b54).
- Seat: rpg-ubuntu-measure-cache-host-neutral (ticket and ruling commits only, plus this handover copy). No PR comes from the seat branch; the PR comes from -impl.

## DONE (all closed on -impl, done_checker finalize PASS for each)
- TCK-20261027-RPG-MEASURE-CACHE-DEFAULT-HOST-NEUTRAL: 8d57778d7. Reviewed OK.
- U3 t1 TCK-20261005-WORLD-ASSEMBLY-LATENT-AND-DEAD-PATHS: 402c45e9e. All 24 resolved worlds are sha-identical. Ask A, the two world_composition_assembly mechanisms.yaml statements rpg-planner OK'd: d6d3f51b6.
- U3 t4 TCK-20261004-MEASUREMENTS-TAKEN-VIA-A-NON-RUNNING-WORLD-DEFINITION: f51b709b8, plus the COMBAT-TACTICAL-PATH retirement line at 8875b8015.
- U3 t2 TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS: 53e30c481.
  - Deletes the dead SkillScalingService (src/progression/skills.py) and EnvironmentCapture (src/core/governance.py) twins.
  - Adds the guard tests/unit/core/test_same_name_class_guard.py.
  - CROSS-DOMAIN EDIT: in tools/mechanism_registry/mechanism_registry_completeness_check.py, the WIDER_PENDING row for the deleted twin is removed and 5 pins move in tests/unit/tools/test_mechanism_registry_completeness_check.py.
  - agent-working-planner AGREED on 2026-10-28 (recorded in the ticket). Its asks: re-run that test file after the last origin/main sync; the PR body names this as a cross-domain edit made with its agreement; it reviews on the PR.
- U3 t3 TCK-20261004-RENDERING-EVIDENCE-PINNED-TO-A-FROZEN-WORLD-SNAPSHOT: b8a9c8107.
  - The 6 frozen tests are renamed test_frozen_reference_*.
  - Adds 4 live tests on frontier_living_world, with exact pins as rpg-planner OK'd.
  - INFRA-373 is rewritten and the INFRA-370/371/372 test_paths repointed.
  - Stale TVD and CV figures are corrected.
  - rpg-planner's ruling is recorded word for word in the ticket.
- Rulings: agent-working/staging_artifacts/TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS/rpg_planner_rulings_2026-10-27.md (2302ed285).

## LEFT (for u24 unless ubuntu finishes the proof first)
1. The paired proof: --neutral, 3 worlds, seed 42, 1000 ticks, --jobs 2, MemoryMax=3G, RPG_MEASURE_CACHE set explicitly.
   - Lead allows it on ubuntu only while loadavg1 < 1.5, /data >= 10 GB and swap is flat. At the shutdown call those failed (load 4.59, 9.8 GB, 3 GB swap in use).
   - If it never ran here, it moves to u24's heavy slot via lead-planner-u24, on the pushed -impl head.
2. Then make code-health (ruff + complexipy + line_count, not ruff alone), lint-imports, and tests/unit/tools.
3. Re-run test_mechanism_registry_completeness_check.py after the final origin/main sync (agent-working-planner's ask).
4. The owner's push go, then the PR rendered with tools/delivery/pr_render.py, naming the WIDER_PENDING cross-domain edit. Then CI.
5. MERGE PRECONDITION: rpg-planner (u24) runs AC4 of the measure-cache ticket (the u24 cache hit) on the PR head before the owner merges. lead-planner gates the merge command on this.

## Filed, in todos/, not dispatched (they ride the batch PR)
- TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER.
  - Part 1 is measurement only: a positive-controlled counter, run under a heavy slot. It can be dispatched after U3. Report to rpg-planner before any regrading.
  - Part 2 is BLOCKED on u24 HUNGER step A and on TCK-20261027-CAPACITY-GATE-FIRST-RECORD-OF-KIND-IS-DEAD-SO-LIVE-SIBLING-NEVER-RESUMED.
- TCK-20261027-LEGACY-RECIPE-REGISTRY-AND-BLACKSMITH-ACTION-UNREACHED (P3).
- TCK-20261027-WORLD-COMPOSITION-AUTHORED-FIELDS-SILENTLY-IGNORED. It needs data/worlds, so it waits for rpg-planner's release.

## Queued after U3 (ubuntu plan; u24 decides now)
- U4: #626 (INFRA-430/431 schema 1.0 vs 1.3) and the first parity-ledger paydown children. DON'T TOUCH STRAT-285/286/287, TOWN-205, or divergences 2.136–2.138. A hash-neutral proof is required.

## Owner to delete (merged or finished branches)
- Remote and local: rpg-ubuntu-semantic-foundation-batch1, rpg-ubuntu-semantic-foundation-batch1-impl, rpg-ubuntu-dead-systems-cited-claims, rpg-ubuntu-dead-systems-impl, rpg-ubuntu-craft-unknown-recipe-guard, rpg-ubuntu-craft-unknown-recipe-guard-impl.
- Older: frontend-dependency-security, frontend-lockfile-security-refresh, frontend-major-dependency-moves.

## Notes
- On ubuntu ~/.cache sits on /data, so set RPG_MEASURE_CACHE explicitly there.
