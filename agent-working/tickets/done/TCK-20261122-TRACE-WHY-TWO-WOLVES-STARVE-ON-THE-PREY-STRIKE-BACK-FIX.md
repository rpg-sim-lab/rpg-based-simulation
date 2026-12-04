---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
phase: done
date: 2026-11-22
tags: []
---

# TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX

## Title
Trace why two wolves starve on the prey strike-back fix (#992) but not on main: hunts refused, or a fallback that never takes over

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P1

## Request Summary
testing-planner's gate read of #992 (head dffe0a6e14e98369d272135108ead954a5e0a536; #715 7079655858) shows 2 NEW V3 rows that main 67c65321 does not have:
- frontier_living_world s42: wolf 47 starves at t3553;
- frontier_living_world s45: wolf 49 starves at t3969.
In both, HUNT_EAT_RAW and SCAVENGE are untried.

rpg-designer (via lead-planner-u24 and lead-planner, #715 7080174874) asks for a read-only side-by-side trace to choose between two readings:
- (a) EXPOSED: prey now lawfully strike back, so hunts fail, and the fallback does not take over;
- (b) REGRESSION: #992 removed `attack_allowed`'s target-task clause, so attacks main allowed are now refused (FRIENDLY_FIRE_ILLEGAL).

Owner dispatch GO: #715 7080441579, recorded word for word in the stored artifact below.

## Scope
- Build on a new branch off 67c65321, touching tools/rpg_measure/** and tests/tools/** only.
- Reuse the approved subject_trace kit (subject_trace_run.py, subject_trace_spy.py, subject_trace_launch.sh), with these changes:
  1. A `plan` subcommand: hand-written subjects (`--subject seed:id:lo:hi`) written as subjects.json in the existing schema, with the plan's sha256 pinned in the record set.
     - s42 wolf 47, window 2953-3653;
     - s45 wolf 49, window 3369-4069.
     Counterparts (any entity in a legality call with the subject inside its window) are recorded as rows of the subject, never as new subjects.
  2. Spy reads added per subject tick, all read-only calls of existing pure functions:
     - hunger and the other biological need fields;
     - `ways_in_reach` and `open_food_step_kinds` (src/ai/goals/ways.py);
     - hits taken (source id and hp delta from the typed hit record);
     - carcasses within the subject's way range (id, tile, distance).
     The legality wrap stays as it is (target, legal, reason, failure_text for every in-window call).
  3. Arms: NEW = dffe0a6e1, BASE = 67c65321, on fresh git-archive trees verified against ls-tree.
     - 2 seeds x 2 arms x (plain, then spy) = 8 processes at 4100 ticks;
     - the spy hash must equal the same run's plain twin.
  4. VOID rules: the existing ones (twin unequal, spy exception = exit 8, 0 rows in a window, offset drift, plan sha mismatch), plus VOID if NEW s42 wolf 47 does not die of starvation at t3553, or NEW s45 wolf 49 at t3969. BASE alive is expected context.
  5. Summary, side by side per wolf and arm, with no verdict line:
     - attempts per target with the legality reason counts, and the FRIENDLY_FIRE_ILLEGAL rows on NEW that BASE does not have at the same (target, tick);
     - hunger and hp curves; hits taken by source;
     - open ways and steps as runs; carcasses in reach;
     - per wolf, its last HUNT target and why the hunt ended (prey dead, prey out of range or fled, prey struck back, hunt refused), if the rows allow it (lead-planner's addition).
  6. Folded in from TCK-20261122-TRACE-KIT-CALENDAR-LOAD-WRITES-BYTECODE-INTO-A-FROZEN-TREE (closed by this kit's PR):
     - frozen-tree loads are immune to bytecode writing;
     - the heavy check also refuses on any other process pinned to cpus 4-5, including perf's obs_cost_arm;
     - the END wall= log line uses the process's own time;
     - the MotiveReads docstring is fixed.
- New controls:
  - plan-schema round trip;
  - each new field on a 300t fixture;
  - the summary surfaces a planted NEW-only FRIENDLY_FIRE_ILLEGAL row (one firing case, one non-firing case);
  - the hunt-end classifier;
  - the bytecode control (fails on the old loader);
  - the heavy-check control (catches an obs_cost_arm-shaped process pinned to cpus 4-5, and never matches its own shell).

## Out of Scope
- Any change to src/, or to #992 itself. Which reading holds is rpg-designer's ruling.
- Gate known entries or a cause ticket: filed by their owners after the ruling.
- Sealed run dirs from earlier traces: never edited.

## Acceptance Criteria
1. The kit shas and controls are verified by rpg-planner-ubuntu, S2'd via lead-planner, and approved by rpg-designer before any run.
2. The smoke (300t, NEW s42 plain + spy) and the full run each go under their own lead GO with a record set.
3. The full run is sealed (SHA256SUMS), with no VOID reason, and both NEW deaths are reproduced.
4. The summary gives every item in Scope 5 for both wolves on both arms.
5. The raw rows and summary reach rpg-designer via lead-planner.

## Related Tickets
- TCK-20261122-A-PREY-MAY-NOT-STRIKE-ITS-PREDATOR-BETWEEN-THE-PREDATORS-BLOWS (#992)
- TCK-20261122-TRACE-KIT-CALENDAR-LOAD-WRITES-BYTECODE-INTO-A-FROZEN-TREE
- TCK-20261121-MEAT-EATERS-IN-FRONTIER-LIVING-WORLD-ATTACK-PEOPLE-FORTY-TIMES-MORE-AFTER-THE-NIGHT-AND-SLOT-FIXES

## Related Docs
- tools/rpg_measure/person_attack_kit_note.md
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/owner_dispatch_go_2026-11-22.md
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/designer_kit_approval_and_smoke_go_2026-11-22.md
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/rpg_designer_992_ruling_2026-12-04.md (the ruling, byte copy of draft sha256 5c8cc9b531c789a1efeacb77d9110e9c266f5821da603f7716e0b2977df390b5)
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/sealed_read_ecd6f8d8/ (byte copy of the sealed full read, seal fd4aae34920324ccc066b2ef1f0a90dbd63ea0e9f446ec1eb4660ea370494699; from transit commit 87849eb3c)
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/sealed_read_ecd6f8d8_RENAMES.md (every renamed file, sha256 of each, and the seal re-check command)

## Related Code Areas
- tools/rpg_measure/subject_trace_run.py, subject_trace_spy.py, subject_trace_launch.sh, person_attack_summary.py
- src/engine/hostility.py (attack_allowed; read only)
- src/ai/goals/ways.py (read only)

## Assumptions / Open Questions
- rpg-planner-ubuntu's expectation, not verified: reading (b) can bite only on attacks where neither side appraises the other as PREDATION and no recent hit exists (for example a wolf's defensive swing at a non-prey attacker), not on plain hunts. The data decides.
- "Closed reasons" for a way go only as far as the code exposes them. For a closed step, the kit records the step's inputs, not a reason string.

## Durable state, lifecycle and clocks
N/A: no src/ change; the kit only reads a state copy and writes its own run directory, which is sealed and stored here as evidence. Nothing durable in the simulation changes.

## Implementation Notes
- Kit built on branch rpg-ubuntu-wolf-starve-read, head ecd6f8d8a (tools/rpg_measure/** and tests/tools/** only; no src/ change). Smoke and full run went under their own GOs (designer kit approval and smoke GO in the stored artifact above); the full read was sealed (fd4aae34…) and reached rpg-designer-ubuntu through transit commit 87849eb3c, which was never merged.
- Close PR (owner #1045 7417396323, "Yes, build, push and open the PR"): the same branch merged with origin/main 183db2e9c (merge, no rebase), plus this ticket, the evidence and the ruling. No src change, no run.
- Evidence storage: `.gitignore` drops `*.json` (except `manifest.json`) under stored_artifacts and `*.log` everywhere, so those files are stored byte for byte as `<name>.txt` (the repo's `.txt` twin convention); the SHA256SUMS and its seal log are verbatim, so the seal stays checkable. Rename table: `sealed_read_ecd6f8d8_RENAMES.md`.

## Test Summary
- `tests/tools/test_wolf_starve_kit.py`, `tests/tools/test_person_attack_kit.py`, `tests/tools/test_subject_trace_kit.py` on the merged branch: 170 passed (log `/home/vboxuser/hc-wolf-close/kit.log`).
- Seal: `sha256sum SHA256SUMS` in `sealed_read_ecd6f8d8/run/wolf/` gives fd4aae34…, and all 41 entries check against the stored names.

## Files Changed
- tools/rpg_measure/: pinned_check.py, subject_trace_summary.py, wolf_starve_kit_note.md, wolf_starve_launch.sh (new); person_attack_launch.sh, person_attack_spy.py, person_attack_summary.py, subject_trace_launch.sh, subject_trace_run.py, subject_trace_spy.py (changed)
- tests/tools/test_wolf_starve_kit.py (new)
- agent-working/stored_artifacts/TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX/ (evidence, ruling, record artifacts)

## Completion Summary
Closed on rpg-designer-ubuntu's ruling of 2026-12-04: (a) EXPOSED, not a #992 regression; #992 needs no fix. The sealed `cell_validity.json` (which marks the NEW cells VOID) is overridden by the ruling for this read, not edited. The ruling, word for word (draft sha256 5c8cc9b531c789a1efeacb77d9110e9c266f5821da603f7716e0b2977df390b5):

````markdown
# rpg-designer-ubuntu ruling on the #992 wolf-starvation read, 2026-12-04 (received by rpg-planner-ubuntu, cross-session message; recorded verbatim in substance)
Ticket: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX (todos/ on rpg-ubuntu-planner-filings). Evidence: transfer-wolfstarve-992-ecd6f8d8 (87849eb3c), seal fd4aae34…; kit ecd6f8d8a.

VERDICT: the NEW cells count as evidence; (a) EXPOSED, not a #992 regression. #992 needs no fix.

1. Cell validity (rule 1 asks: same cause, tick within ±2; not on which row the spy first sees the record). NEW s42 spy rows from t3554: typed record {cause STARVATION, tick 3553, last_attacker_id 30}; passive cause STARVATION at t3553; delta 0. s45 the same at t3969. Twins equal in all 4 cells. NEW s42 and s45 satisfy rule 1; the VOID comes from the instrument (the spy keeps the null record from first sight and never updates it). The sealed cell_validity.json stays as it is; this ruling overrides it for this read. Spy defect = nit for the next kit, not a re-run.

2. (a) vs (b).
- (b) predicts hunting attacks refused with FRIENDLY_FIRE_ILLEGAL. Not shown: every refused call at hunt target 30 is OUT_OF_RANGE (11 of 15 on s42, 16 of 20 on s45); 0 FRIENDLY_FIRE rows on s45, same death.
- The 3 FRIENDLY_FIRE rows on NEW s42 (t3151 target 38; t3481, t3482 target 37) fall where open_food_steps is empty (t3132-3161, t3322-3553); no food step aimed at those targets, so no refusal blocked a meal. They count under rule 2; nothing ties them to the death. Open (does not change the verdict): what kind are 37 and 38.
- (a) fits both wolves: prey 30 strikes back (s42 2 hits, 36 dmg, hp 23->6 by t2975, 3 after t3186; s45 3 hits, 48 dmg, hp 52->3, t3626-3664); hunt ends with prey 12 tiles away, beyond HUNT_RADIUS 10; all food ways closed at hunger 100 (s42 t3322-3553, s45 t3709-3969); starvation drain takes the last 1-3 hp.
- BASE shows the same gap with no ways at all (s45 t3642-3841 at hunger 100; last hunt of 30 also ends beyond the radius); that wolf survives only on hp 39-44. The missing fallback predates #992; #992's lawful strike-back only lowers hp enough for the gap to kill.

3. Consequence. #992 needs no fix. A wounded predator that cannot catch prey and has no other food way is a design/balance question (rest, regenerate, scavenge further), under the owner's no-balance-in-M1 rule; an occasional wounded wolf starving is a reasonable outcome in genre terms. Not filed. If parked, form: "Parked: waits on decision <ref> since 2026-12-04". The levelling series does not change the verdict (only the hp margin may have moved).

Kit nits for the next kit (not a re-run): spy death_records stored at first sight never updated; hunt-end classifier labels OUT_OF_RANGE as hunt_refused.
````

Known gaps (kit defects for the next kit; no re-run):
- the spy stores `death_records` at first sight and never updates them (this is why the sealed cell_validity marks the NEW cells VOID);
- the hunt-end classifier labels OUT_OF_RANGE as `hunt_refused`.

Also closes TCK-20261122-TRACE-KIT-CALENDAR-LOAD-WRITES-BYTECODE-INTO-A-FROZEN-TREE, whose fixes are folded into ecd6f8d8a.
