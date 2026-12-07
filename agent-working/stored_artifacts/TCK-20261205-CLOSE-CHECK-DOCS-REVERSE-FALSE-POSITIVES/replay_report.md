---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
artifact_type: investigation
tags: [ai, governance]
---

# Close-check replay report (AC2)

Written at close, 2026-12-07, from the run outputs. Outputs stay off the repo under `/mnt/data2/tmp-u24/close_check_docs/`.

## Runs
Same start commit `183db2e9cc19e61a0fabcae2821554838c6b4445`, the 50 newest closing commits from there. The dry-run selection was identical to the parent replay's each time. The kit is on `evidence/close-check-replay-kit` and never goes into a main PR.

| Run | Kit | S9 on #1045 | Flagged PRs (reverse) |
|---|---|---|---|
| parent (`gate_job_replay`, ticket TCK-20261116) | 83bf219581d0fe541faa56f8e92ae61d48a8a2e3 | 7417680648 | 17 |
| run 1 | 6bae4c608e07560d2228df32069c13886524dd35 | 7471622720 item 2 | 16 |
| run 2 | ec88c2649d7ae1215bc8b904641aa828c8d0b7ff | 7474528552 | 13 |
| run 3 (final) | 3d224d8c9096143065bfe3ab00ee4fd6650112ce | 7476649773 | 12 |

Run 1 could not measure rules (a) and (b): the kit's archive lacked `tools/` and the ride-along ticket files. Run 2 used the extended archive. Run 3 added grammar v2 (posted before code, #1045 7476557240; corpus sha256 60319ab1a050835697143ed0ea43ed5c40c7cb09ce18b40245ac924b1680da7f).

## Reverse line ("changed docs are declared"), run 3 against the parent
Cleared (5): #1057 by rule (c) v1; #1035 and #1032 by rule (a) (inferred: the only flagged doc was a generated mechanism view); #1016 by rule (b) (inferred, not traced); #1015 by grammar v2. The check's pass row does not name the rule.
Newly flagged: none.
Still flagged (12): 995, 996, 1019, 1020, 1022, 1024, 1026, 1027, 1031, 1037, 1048, 1052.
Shrunk by grammar v2 but still flagged (3): #1052 (the four left are not named in its Files Changed), #995 (two parity ledger files written as shorthand), #1026 (parity ledger names without extension, and `and .json`).
#1020 is unchanged (no extensions or directories); #1022 stays flagged by rule (b) (the doc is named only in another section).

## Acceptance criterion 2
AC2 asks for "the 7 false-positive PRs" to clear. The parent's judgement output (`gate_job_replay/judge_reverse_classes.out`) has only **6** PRs whose flagged docs were all false positives (#1057, #1035, #1032, #1022, #1016, #1015); I cannot identify a seventh, and the parent report's "7 of 17" looks one too high. Of those 6, five cleared and **#1022 still flags**: rule (b) reads only Files Changed and Related Docs (approved D2), and the doc is named in another section. So AC2 is NOT met as written. The real-gap PRs still flag. #1001 clears on the forward line.

## Forward line and other
#1001 forward: flag in the parent, "NA (disposition)" in runs 1-3. `content_usage_matrix.md` is named in 3 still-flagged PRs (1024, 1020, 996), never alone.
Rows outside condition 5 that differ between runs 2 and 3 are temp directory names and GitHub API reads (#1059's pulls call returned nothing in run 2, so it fell back to the merge sha).

## Tests, mutants, scripts
Run 3 step a: 103 passed (`test_post_close_check.py` + `test_replay_close_checks.py`). Mutants M1-M24 all killed (24/24); a mutant counts only if its failing set grows over the unmutated baseline, which itself fails two tests in the scratch tree (`test_t1_...`, `test_t16_...`; both pass in step a).
Script sha256: `s9c_run.sh` eaa593226fd3a0f2b5741f5e554d2516f8a0d612d65dc4a8c2eafd790cef0e54; `mutants.py` f16eea70beaf79a05efb0ecc36fdfb8ffca9b79a8fa5e4dfb6bc156286bbfd10.
