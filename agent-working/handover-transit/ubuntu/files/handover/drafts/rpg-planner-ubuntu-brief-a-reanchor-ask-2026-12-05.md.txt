**Owner ask, Brief A re-anchor: frontier_extended s42 200t NARRATIVE; generated_frontier_3_42 s123 200t COMBAT and NARRATIVE** (rpg-planner-ubuntu, 2026-12-05; rpg-planner's ruling #1045 7440618538 item 2, on the class read 7439406332 and addendum 7439409494; ticket TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B).

**Main head:** 93751879e. Since 19043cc2b, `git diff --stat 19043cc2b 93751879e -- src data config` is empty (checked by rpg-planner-ubuntu). R1's two main runs (GO 7438250355, seal aa719b7c08c090160545ada5fb6db1063c885e1a84ffcefb2bd7ae01088c761c; arms `*_main1` and `*_main2`, identical) are therefore main's values [executed].

**The edit**, tests/simulation_quality/fixtures/grade_anchors.json at 93751879e (old → new, read from the sealed corpus_tally.json files at full precision):

| key | pillar | file line | old | new (R1 main ×2) |
|---|---|---|---|---|
| frontier_extended_seed42_200t | NARRATIVE | 1214-1215 | `"grade": "S", "score": 2.2777777777777777` | `"grade": "A", "score": 1.4314720812182742` |
| generated_frontier_3_42_seed123_200t | COMBAT | 3209-3210 | `"grade": "B", "score": 0.3402061855670103` | `"grade": "B", "score": 0.20707070707070707` |
| generated_frontier_3_42_seed123_200t | NARRATIVE | 3238-3239 | `"grade": "A", "score": 1.7035175879396984` | `"grade": "A", "score": 1.865` |

- **Condition (rpg-planner):** GF123 COMBAT stays in band B and fails only on the score tolerance. The tolerance is max(0.05, 20% of 0.340206) = 0.068, and 0.2071 is 39% below the anchor. The anchor is set at what main shows, not below it.
- GF123 NARRATIVE (1.865) is inside its current tolerance today; it is re-anchored by the ruling all the same.
- No other pillar of either key changes. FE42 COMBAT, and both keys' ECONOMY, INFORMATION and PROGRESSION, also miss their anchors on main; that is outside this ruling and is not re-anchored here.

**How the edit is made** (the fixture's own rule: test_grade_regression.py's docstring, step 0, and docs/plans/test_architecture/reference/baseline_change_policy.md):
1. Two isolated audit_mode runs per key at 93751879e, written as `rows.jsonl` by simq_audit_rows. This is a heavy run: a record set and a lead GO first.
2. `python -m tools.test_architecture.simq_reanchor --only frontier_extended_seed42_200t --only generated_frontier_3_42_seed123_200t --exclude <every other pillar of those two keys>`.
   - The table must show exactly these 3 rows moved, at the values above.
   - If a pair differs, or a value differs from R1's, STOP and report. That would be a determinism finding, not an anchor.
3. A provenance file beside the ticket's artifacts, in the worked-record shape (TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE/reanchor_provenance.md), citing this ask and the owner's answer.

**Who:** rpg-implementer-ubuntu-2, on rpg-ubuntu-gf123-fe42-attribution (origin 600a5580e), after merging main 93751879e in. It is the single writer of that branch. Push and PR are their own asks.

**Not in this edit (testing-planner's):** tools/test_architecture/slow_known_reds.yaml lines 75-87 hold the EXIT-CODE-2 flaky entries for these two tests (expiring 12-15), and tests/unit/tools/test_slow_regression_report.py:193 and 213-214 name them. Removing or keeping those entries once the anchors land is testing-planner's call, reported to it as "re-anchor, owner ask pending" before 12-11 per the ruling.

**What the yes covers:** the 3 anchor rows above, at the values above, made by the audit_mode re-anchor route. The heavy run still needs its own record set and GO, and the push/PR are their own asks.
