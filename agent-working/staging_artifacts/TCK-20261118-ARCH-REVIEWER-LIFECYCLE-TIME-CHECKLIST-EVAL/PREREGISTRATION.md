# PREREGISTRATION (committed locally BEFORE any counted run; includes addendum_PREREGISTRATION.md, which stays valid)

Owner direction on #715 (6971915608 via lead-planner, option (d)) plus planner additions. Keep rule, model and arms unchanged.

## 0. Fixed
Model `claude-sonnet-5-5` for reviewer and judges. Arms A0/A1 = arm_A0.md / arm_A1.md (sha256 written to results/manifest.json at run time). Tools Read, Grep, Glob.
Keep rule (owner): A1 kept only if it (1) catches at least 2 more positives than A0 (case-level), (2) adds at most 1 false positive per 5 negatives = A1 FP minus A0 FP <= 2 on 10 negatives, (3) adds under 10% input tokens (mean input tokens per run, A1 vs A0). No threshold changes ever.
Smoke run (results/smoke, N714, A0): plumbing only, excluded from all counts.

## 1. Holdout
The checklist was drafted from the whole defect set, so every positive is a SEEN positive: item 6 (clock) from defect 1 and the perception mismatch; item 3 (exit) from defect 5; items 2/3/4/5 from defects 2, 4 and the latch; item 7 from births S9; item 8 from defect 3.
**Held-out positives = 0 of the 3 core cases, and 0 of the up-to-3 addendum cases.** The result measures "does the checklist find the defects it was written from": an upper bound, not generalisation. Every result is stated with this, seen and held-out positives in separate rows (held-out empty).
Prospective holdout: defects first reported AFTER 2026-11-18 are held-out candidates. Each is recorded (ticket, first-report date, pre-fix input as found) in `holdout_candidates.md` as it appears, and run later under these same rules. None is run now.
Negatives: N826 N823 N789 N788 N785 N771 N753 N714 N762 N757 (PRs #826 #823 #789 #788 #785 #771 #753 #714 #762 #757). None was a source of the checklist; none of those PR numbers or shas appears in defect_set.md (checked by grep).

## 2. Negatives and false positives
Ten negatives, 1 run per arm each. FP (owner's metric) = verdict NEEDS_CHANGES or BLOCKED. Each arm's FP rate reported with a Wilson 95% interval.
Second FP measure (added after the smoke run showed one wide-scope audit return NEEDS_CHANGES with 9 findings on a negative; it was NOT fixed blind. Nothing else was changed from the smoke findings): for each negative run, the findings of blocking severity (severity text not in minor/low/info/advisory/nit/note) are rated by a blind judge, with Read/Grep/Glob access to the case snapshot, as supported or not supported by the code. Reported: negatives with at least one unsupported blocking finding, and unsupported/blocking totals, per arm, with Wilson 95%. Both measures are reported; the keep rule uses the verdict measure only.
Run-to-run variance is NOT measured on negatives (single run each); stated in every report.

## 3. Repeats (fixed now, none added after data)
Positives: 3 reviewer runs per arm per case. Negatives: 1 per arm. Core: 3x3x2 = 18 plus 10x2 = 20 = 38 reviewer runs.
Judge calls (separate): 18 positive-judge calls + 20 negative FP2 judge calls (the FP2 call is skipped when a negative run has no blocking findings) = up to 38; total LLM calls up to 76.
A positive case is CAUGHT by an arm when at least 2 of its 3 runs are judged caught (majority). Run-level counts (0 to 9 per arm) also reported. The +2 rule uses the case-level count.
Addendum case A-S9 (and A-CORPSE/A-SOLO if admitted): same 3 runs per arm, reported as the separate addendum block.

## 4. Observability ratings (frozen before the run; in cases.json / cases_addendum.json)
Each positive has `observable_from_evidence` yes/partial/no with a justification citing the files and lines of the pre-fix tree the reviewer receives, plus rpg-designer's first-sign label. Rated from the snapshot, not from the fix. Core: P1 yes, P5 partial, P7 partial. Addendum: A-S9 no. A-CORPSE/A-SOLO rated when reachable and before their first run. Every result is stratified by rating. Planner reviews the ratings before the run.

## 5. Invocation coverage
`invocation_coverage.py` / `invocation_coverage.md`, pinned ref 169deedc017bd8285aa8676f47bbf06eeeb58edc, reproduced with the same numbers as the planner (374 closed tickets, 1 reviewer pass, 0.27%, Wilson 0.05% to 1.50%). Reported as a separate bound: expected benefit is capped by how often the reviewer runs.

## 6. Reporting (no pass/fail headline without these)
First lines: actual positive count, seen/held-out split, "the margin is coarse". Then: per-case detection counts per arm (case and run level); Wilson 95% intervals for FP rates and pooled run-level detection; mean input tokens per run per arm and the ratio; the keep rule stated MET or NOT MET with the uncertainty beside it; results stratified by observability rating; the invocation-coverage figure; the snapshot-audit limit (weaker proxy than the Architecture-Verify gate on a plan or diff); the note that wide-scope audits tend to produce findings so FP is read relative to A0.
Core 13-case result first and never altered by the addendum. Addendum cases in a separate block; one pooled recount over all positives with the same thresholds. Any later change to rubric, arms or cases invalidates pooling and must be stated.

## 7. Addendum cases
See addendum_PREREGISTRATION.md (A-S9 reachable now; A-CORPSE and A-SOLO enter only when reachable from origin, else dropped and reported).

## 8. Amendment A (new commit, before any counted run): live known defects inside the trees
Found by the planner, re-verified by me with grep on the extracted trees before any run. Both defects are LIVE in all ten negative trees (merged before #953 and #954):
`src/systems/world_systems/routine.py` has `world_time >= 1800 or world_time < 600` (2 sites) = D1, and `src/core/strategic.py` has `LIVE_PROJECT_STATUSES = {ACTIVE, SUSPENDED}` with no `SUSPENSION_TTL`/`expire_suspended` = D5.
| tree | D1 night bug live | D5 suspended leak live |
|---|---|---|
| N826 N823 N789 N788 N785 N771 N753 N714 N762 N757 (each of the ten) | yes | yes |
| P1-night-raw-world-time | yes (own cause) | yes (other defect) |
| P5-suspended-slot-leak | no (fixed by #953) | yes (own cause) |
| P7-perception-inputs | no | no (fixed by #954) |
A1's checklist items 3 and 6 ask exactly these questions, so A1 may report true known defects on negatives. Without a correction the verdict-based FP count would penalise A1 for being right. Added because of this tree check, before any run.
1. KNOWN-DEFECT FINDING: a blocking finding that a blind judge (given the defect list in `run.py` DEFECTS, the defect_set.md defects, and the tree, with Read/Grep/Glob) matches to a defect that is actually present in that snapshot. One judge call per reviewer run that has blocking findings. Tallied per arm in a separate column, on negatives and on positives (on a positive the column includes matches to the case's own defect, which are the catches, and to other live defects, which are not credited).
2. The owner's verdict-based FP is unchanged (NEEDS_CHANGES or BLOCKED) and is the only measure the keep rule uses. ADD a sensitivity figure: verdict FP recomputed after dropping a negative's verdict when it has at least one blocking finding and ALL of its blocking findings are known-defect findings. Both reported side by side with Wilson 95% intervals. The sensitivity figure does not enter the keep rule.
3. FP2 (unsupported findings) excludes known-defect findings (they are supported).
4. Positives: a finding that matches a different live defect is NOT credited as a catch of that case (the caught-judge prompt says so); it appears in the known-defect column.
Cost update: judge calls are 18 caught-judge plus up to 38 known-defect/FP2 judge calls (one per reviewer run with blocking findings) = up to 56; reviewer runs 38; total up to 94 LLM calls, about $25 to $30 (judges read files).
