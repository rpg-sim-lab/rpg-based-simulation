---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING
artifact_type: test_plan
---

# Test plan

## Step 1 (rows and record; nobody uses them)
`tests/unit/content/test_action_rows.py`, `tests/unit/core/test_action_record.py`:
- every load refusal names the file and the row;
- length at attribute 5, 15 and far above, and for `from_target`;
- clear and set in one tick, both orders;
- save round trip with and without a record; an unknown action name loads idle;
- hash with and without a record;
- the busy question: idle, working, sleeping, resting;
- a row added in test data only is accepted and gives its length;
- an untrusted worker update cannot write the record.

## Later steps (from plan section 7, "Proof of the first change")
Real-kernel scenes for two kinds, each with a control: harvest to the end; hit and flee in one tick; hard hit stops, small does not; gnawed harvester decides; collapse at work; two at one tree; shift stopped halfway paid in part (and the last-tick hit); no blow from a bar filled during work; save and load mid-action; every row field changed in data only.
