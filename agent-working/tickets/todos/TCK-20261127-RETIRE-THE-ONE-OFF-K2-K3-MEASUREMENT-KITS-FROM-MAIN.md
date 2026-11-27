---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261127-RETIRE-THE-ONE-OFF-K2-K3-MEASUREMENT-KITS-FROM-MAIN
phase: open
date: 2026-11-27
tags: [testing]
---

# TCK-20261127-RETIRE-THE-ONE-OFF-K2-K3-MEASUREMENT-KITS-FROM-MAIN

## Title
Retire the one-off K2/K3 measurement kits from main, and write the kit-retirement rule into tools/rpg_measure/README.

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Owner ruling #715 7207679037 (via lead-planner-u24, 2026-11-27):
- A one-off measurement kit lands with its fix.
- After its ticket closes and its result is recorded, the kit and its tests/tools test are deleted from main. The ticket's stored artifacts note the merge sha to recover it from.
- Shared tooling stays: paired, arm_child, env_digest, kit_preflight, stats, replay_digest_*, subject_trace_*.
- The DEATH-CLOSES and births kits retire when M1 closes (not in this ticket).
Filed by rpg-planner. It rides the next rpg PR under the ride-along rule.

Import check (inspected, git grep on origin/main 4af5ef2a3, origin/rpg-death-closes-projects 26c0bf7c2 and rpg-u24-wild-births-2, 2026-11-27):
- The four K2/K3 kits have NO importer outside their own files and tests, except tests/tools/test_file_names_carry_meaning.py:265 and :277, which use their file names as examples of good names.
  - service_refusal_and_need_switch_count_*;
  - inn_refusal_blocker_ownjob_*;
  - need_project_cleared_trace_*;
  - escalated_need_switch_ownjob_*.
- person_attack_* is NOT a pure one-off. Shared tooling and a live kit use it:
  - subject_trace_launch.sh:41 imports person_attack_run, and :76/:83/:88 pin and copy person_attack_spy/summary/run/tree_check/watch;
  - subject_trace_run.py:224/:304 load person_attack_run and person_attack_summary;
  - subject_trace_spy.py:245-263 uses person_attack_spy's LoggingErrors, inject_no_replay_if_recording_off and MotiveReads;
  - replay_digest_launch.sh:38 uses person_attack_tree_check.py;
  - tests/tools/test_subject_trace_kit.py:16-17 imports from test_person_attack_kit and person_attack_summary;
  - the DEATH-CLOSES kit (death_closes_project_spy.py:180, death_closes_project_tree_check.sh:11) loads person_attack_spy and person_attack_tree_check.

## Scope
1. Delete from main the four K2/K3 kits (every tools/rpg_measure/<name>_* file) and their tests (tests/tools/test_<name>_kit.py). Change the example names in test_file_names_carry_meaning.py:265/:277 to kit names that stay (e.g. subject_trace_spy.py, death_closes_project_spy.py), with the assertions unchanged (SETUP).
2. In each K2/K3 ticket's stored artifacts, add a "kit retired; recover from <merge sha>" line: K2 = #1015 merge 0ba291224; K3 = #1016 merge 4af5ef2a3. need_project_cleared_trace: name its ticket and merge sha from git log.
3. person_attack_*: do NOT delete in this ticket. Either (a) list it as shared tooling in the README, or (b) a follow-up moves its shared parts (LoggingErrors, inject_no_replay_if_recording_off, MotiveReads, the tree check, move_tree_runs, hit_states) into a shared module, after which person_attack's one-off parts retire. rpg-planner picks (a) for now; (b) is filed as a follow-up only if the lead wants it.
4. Add to tools/rpg_measure/README the retirement rule (the owner's ruling, with its comment id), the shared-tooling list (with person_attack_* marked shared-by-use), and the recovery-by-merge-sha note. Update the old→new name map if it lists the retired kits.

## Out of Scope
- The DEATH-CLOSES and births kits (they retire when M1 closes).
- Any change to shared tooling.

## Acceptance Criteria
- None of the four K2/K3 kits or their tests are on the branch; `git grep` for their names finds only the README map/history lines and stored artifacts.
- tests/tools passes (the file-name test included), plus code-health and mypy.
- The README carries the rule plus the shared list, and each retired kit's ticket artifacts name the recovery sha.

## Related Tickets
- TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER (K2, #1015)
- TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH (K3, #1016)
- TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST (the file-name test)
- overlap scan: search_docs not run; no other kit-retirement ticket is known to rpg-planner.

## Related Docs
- tools/rpg_measure/README.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261029-A-SERVICE-DISPATCH-THAT-FAILS-EVERY-TICK-NEVER-BECOMES-A-BLOCKER/
- agent-working/stored_artifacts/TCK-20261029-AN-ESCALATED-NEED-THAT-WINS-SCORING-LOSES-THE-PROJECT-SWITCH/

## Related Code Areas
- tools/rpg_measure/, tests/tools/

## Assumptions / Open Questions
- need_project_cleared_trace_*: confirm which ticket owns it (likely K3 phase 0).

## Durable state, lifecycle and clocks
- None.

## Implementation Notes
- Not started. Do it on the next rpg-track branch, after #1018 merges (so the DEATH-CLOSES kit's person_attack use is on main and stays satisfied).

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
