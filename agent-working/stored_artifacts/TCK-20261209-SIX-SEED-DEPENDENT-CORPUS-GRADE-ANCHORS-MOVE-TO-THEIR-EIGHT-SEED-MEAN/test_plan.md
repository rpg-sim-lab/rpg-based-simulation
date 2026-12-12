---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN
artifact_type: test_plan
tags: [testing, corpus, calibration]
---

# Test plan

- New tests for the spread mode of `simq_reanchor.py` (positive; short set; non-ok pillar; neighbour byte-identity; 3-sd flag; grade read off the mean). No host.
- Kit `--keys` test if option A.
- The 6 corpus tests by node id, the readers in the plan table, `generate_corpus_registry --check`: host, `-n 1`, outputs read (a pass is rc 0 and a non-empty .out ending in its summary).
- AC4 lists every reader's result in the ticket.

## Outcome (written at close, 2026-12-10)
Tooling tests 87 / 1536 / 38 passed (one kit test of mine fixed after its first failure); re-measure 48 cells exit 0 with the positive control OK; re-anchor 0 grade changes and every tolerance covering 3 sd; AC4 readers 313 passed, 55 passed with 82 skipped (reasons not read), 6/6 slow corpus tests passed at fe4d7b947. One AC4 attempt was void (script bug, nothing ran) and was rerun under an amended S9. Detail: the ticket's Test Summary.

## Proof Plan
(written at close, 2026-12-10)
- level: unit and slow corpus tests, plus a host measurement of 8 runtime-seed offsets per key.
- proof kind: measured spread (48 cells, positive control) and the readers' own pass/fail.
- oracle source: the re-measured 8-seed means and the shared tolerance (max(0.05, 20%), +/-1 grade); owner rulings #1045 7539158794 and 7575053885.
- expected effect: the 5 mean rows pass at the anchor seed without a known entry; the grade-only row passes on its band.
- selected commands: the three host scripts' pytest steps (tools, readers, 6 slow corpus tests) at -n 1; see the ticket's Test Summary.
