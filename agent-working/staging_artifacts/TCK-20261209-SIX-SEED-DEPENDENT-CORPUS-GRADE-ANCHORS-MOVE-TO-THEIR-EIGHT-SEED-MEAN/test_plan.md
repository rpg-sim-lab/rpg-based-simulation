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
