---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-FOUR-SKILLS-MOVE-FROM-CODE-TO-DATA
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Design-fit reply (architecture-reviewer, on the plan at 91ea308866)

Verdict: FIT_WITH_NOTES. The row has a neutral identity, one home and one accessor, and the next ticket only adds fields. Coupling: none.

All notes were taken into plan.md and test_plan.md: the hash proof counts skills used, sums over learned skills walk a sorted order, the row's comment says what each number means and that reach can only shorten, the unlock check names a missing file, and stale texts are corrected.

One note goes to the next ticket: a skill with a longer reach than the plain blow is never chosen, because the choice and the blow's check both read the body's own reach.

## Second check, on the finished code (edb25b3283..000e73b8a1, 2026-12-29)

FIT_WITH_NOTES, source read only. No change needed. Each skill is one neutral data row, read through one accessor; the code keeps only what an effect means.

For later tickets:
- `power` has no upper limit and no finite check in the settings schema, unlike its neighbours.
- The `starting_skills` ids of the skill profiles are not checked against the rows. Check them once they teach anything (kinds strike in their own way).
- A longer `range` has no effect while a plain blow must be legal first (bodies pick the blow that hurts most).
