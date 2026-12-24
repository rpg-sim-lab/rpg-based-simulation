---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-SCORED-BRAINS-NUMBERS-ARITHMETIC-AND-TWO-SAVED-RECORDS-LAND-WITH-NO-CALLER
artifact_type: investigation
date: 2026-12-24
tags: [cognition]
---

# Investigation

Written during implementation from the parent plan and the code; there was no separate investigate phase.

- The design documents (v3, plan input v2, the answers, the paper sheet) are not in the repository. They were read, read-only, from the main checkout's untracked `.claude/handover/drafts/`.
- The paper sheet compares whole-number (rounded) bids. With unrounded bids, one chase row differs: wolf struck by guard gives `ffSfSS`, the design's table says `ffSSSS`. At the fourth blow flee bids 200.0 and the held strike 199.6. Neither the plan nor the design says the bids are rounded, so `choose` does not round.
- `tests/unit/engine/test_checkpoint_group_fields.py` pins the exact set of `FIELD_RULES` field names; the two new rows are not in it.
