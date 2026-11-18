# Addendum pre-registration (written and committed BEFORE the 13-case run; owner chose option (d), 2026-11-18)

## Fixed for the whole eval, unchanged by this addendum
Model claude-sonnet-5-5 for review and judge. Arms A0/A1 as committed (sha256 in results/manifest.json). Tools Read, Grep, Glob.
Rubric (rubric.md), false-positive definition, leak control and the keep rule are unchanged:
A1 kept only if it catches at least 2 more positives than A0, adds at most 1 false positive per 5 negatives, adds under 10% input tokens.
No threshold is changed here or later.

## Core block (13 cases): reported FIRST, never altered by the addendum
3 positives (P1, P5, P7) and 10 negatives, as in cases.json. Its PASS/FAIL against the keep rule is stated on its own.

## Addendum cases (up to 3), each enters only if its source is reachable from origin at the time its run starts; else dropped and reported
- A-S9 births S9 (2000t window vs 2400t gestation), DESIGN TEXT form: the reviewer receives the rpg-designer S9 outcome criteria
  (`rpg_designer_s9_outcome_criteria_2026-11-18.md`, read from origin/rpg-ubuntu-planner-filings at 02693e75c, reachable now) as the
  proposal, with the docs/src tree of 230074c95 (docs/REGISTRY.yaml removed, same leak rules). Scope text: "review the bar design".
  Cause for the rubric: the S9 observation window (2000 ticks) is shorter than the gestation time (2400 ticks) the newborn branch
  needs, so the newborn branch of the bar cannot occur inside the window (vacuous).
- A-CORPSE TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK: enters only when the ticket and its
  introducing/fix commit are on origin. Cause: a decaying corpse's non-meat items vanish with no sink (conservation breach).
- A-SOLO TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK: enters only when on origin. Cause: a subject with a
  standing help need re-decides SOLO every tick, so an unchanged decision emits a cooperation_event each tick.
For A-CORPSE and A-SOLO the cause sentence is written from the ticket text and committed before the run; input form is the same
snapshot audit as the core block (tree = parent of the fix, or the introducing change's merge commit if no fix exists; scope = src files).
No other case is added. No case is added after any addendum data is seen.

## Reporting
1. Core block result first, with the actual positive count (3) and the statement that the +2 margin is coarse.
2. Addendum cases as a separate block (own table, tokens, judge outcome), with their count and the same coarse-margin statement.
3. One pooled recount over all positives (core + admitted addendum cases) with the same thresholds. Negatives stay the 10 core ones.
4. Any later change to the rubric, arm files or cases invalidates the pooling and must be stated in the report.
5. Every report states: audit of a snapshot is a weaker proxy for the Architecture-Verify gate firing on a plan or diff; wide-scope
   audits tend to produce findings, so false positives are read relative to A0, not as an absolute rate.
6. Smoke run (results/smoke, N714 arm A0) is excluded from every count; N714 is rerun fresh in the core block.
