---
status: historical
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK
phase: done
date: 2026-12-24
tags: []
---

# Test plan

- Unit (`test_decayed_body_leaves_its_goods.py`): plain decay; looted whole, looted in part, eaten at, and refused on the decay tick; meat not on the ground; two bodies on one tick; not yet due; the phase runs on a decay tick. All coin and items are counted before and after.
- Kernel (`test_a_decaying_body_leaves_its_goods.py`): a human and a wolf die and decay (control: fed); a wolf's meal with the decay tick before, on and after it; control: a body that does not decay.
- Changed: `test_corpse_gold.py` runs the decay and then the phase that leaves the purse; no assertion changed.

## Proof Plan
- level: kernel scenario with default flags, plus unit tests of the settling step
- proof kind: regression, red on main's code, with a control
- oracle source: Bible ch. 03 (EXCH-02: goods and coin exist once)
- expected effect: all coin and items in the world stay equal on every tick; the ground holds what the body held, except raw meat
- selected commands: pytest on the two new files, `test_corpse_gold.py`, the allowlist test and the engine and resource unit folders
