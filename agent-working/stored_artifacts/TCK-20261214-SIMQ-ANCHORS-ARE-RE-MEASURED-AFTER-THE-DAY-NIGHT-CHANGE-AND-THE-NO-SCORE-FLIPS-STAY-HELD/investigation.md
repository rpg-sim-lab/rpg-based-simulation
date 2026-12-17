---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD
artifact_type: investigation
phase: done
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Investigation

Written at close, from the run outputs.

## Provenance
- Measured sha: 5f3a0d0f1d638ef3742f5a43ddbd84812ce7ffd2, a git archive (no uncommitted `src/`).
- Recorded: 2026-12-14. Run identity: every run key of the fixture (81), the offset-0 audit_mode pair and runtime-seed offsets k=1..8, spread kit cea7a51749c71633eb971963328ad5e7b3d28b12.
- Cites: owner rulings #1093 7686295454, 7687718968, 7687902546; TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD.
- Before/after of every row, with run ids: provenance.tsv.

## Findings
- On 22a3deb6d (parent of #1123) the two re-checked keys reproduce the f2c89cdaf offset-0 and mean values on all 22 cells. On 5f3a0d0f1 their offset-0 value fails 10 cells. So on these two keys the drift is #1123's.
- On all 81 keys, 137 non-FACTION rows fail their committed anchor at offset 0: 97 keep their grade, 18 change grade, 22 flip between a score and no score.
- The per-pillar split quoted in ruling 7687718968 was off by one for COMBAT and SURVIVAL (corrected in 7687902546). The rule and totals did not change.
