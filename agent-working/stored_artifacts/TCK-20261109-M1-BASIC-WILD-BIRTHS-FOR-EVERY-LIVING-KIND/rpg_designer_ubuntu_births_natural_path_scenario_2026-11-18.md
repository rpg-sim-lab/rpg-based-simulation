---
status: active
layer: world
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
phase: open
date: 2026-11-18
tags: []
---

# Births: the controlled natural-path scenario for newborns in groups (rpg-designer-ubuntu, 2026-11-18, ruling)
- **Basis:**
  - owner direction (#715 6971915608);
  - rpg-designer's S9 rulings (the fallback test, the block rule, W=200);
  - rpg-planner-ubuntu's Q-N1 to Q-N4.
- **The reporting rule, in every report from now on.** Three separate rows:
  - "synthetic" (the CHILD-in-group fallback test);
  - "controlled natural-path" (this scenario: the birth and the join are engine-made, from a typed set-up start);
  - "natural run" (the S9 cells).
  - Neither of the first two is ever cited as full lifecycle evidence.

## Q-N1. How the pregnancy gets in: (b), with conditions
- At set-up, one PregnancyState is written as a **typed update applied through the authoritative apply path** (`ApplyPath.apply_generation`), never by constructing state directly.
- **The update is built by births' own conception-record code**, the same function BirthService uses at conception, called with the chosen mother and father. It is not built by the test. The father's genetics snapshot and the litter therefore come from the real code. The litter is drawn with the profile's keyed draw at the set-up tick.
- `due_tick = setup_tick + N`, with N <= 60, a multiple of 30 so it lands on a check tick.
  - This is the one deliberate departure from a natural conception: conceived_tick is `due_tick - gestation_ticks`, which may fall before the run starts. The test states this in its docstring.
- **Reachability guard:** at the set-up tick, the test asserts that the mother and father satisfy W1 and the mate gate exactly as conception would require. The set-up state must be one the engine could have reached.
- **Rejected: (a)**, conception in the engine. It needs a run of unknown length before a suitable conception happens, which doesn't fit a CI budget. The S9 5000t cell is the natural-run row.

## Q-N2. Group membership: (a) required, (b) reported
- **Required arm (a):** the mother is already a member of a live group, formed through the group service's own formation path. Either run the engine's cooperation phase until the group forms, or apply the group service's own typed formation update through the apply path. No direct group construction.
- **Report-only arm (b):** the mother is near a live group, not a member. It runs if it fits the budget, and the join is left to the engine.
- **The newborn's join is never forced.** If the engine doesn't put the newborn into a group in arm (a) within the run, the test fails with the message "newborn did not join a group via the engine path". That is a finding, routed to me; it is not to be fixed by forcing the join.
  - If the cause is that the engine never admits a CHILD to a group by design, the outcome is: the newborn-in-group axis is "not reachable by design", disclosed, and the test is re-scoped to assert that the newborn stays out of groups. That re-scope comes back to me first.

## Q-N3. What passes
1. BirthService produces the newborn at due_tick (G1), with born + unplaced = the litter (G2), at life stage CHILD.
2. The newborn joins a group through the engine's own path, with no test call.
3. The run continues for at least W+1 = 201 ticks past the join, judged with **s9_spy's own detectors, imported unchanged**:
   - no C3 for any member, newborn included;
   - every group the newborn is in either dissolves through its typed dissolution, or every member makes progress in every W window (no C1/C2).
4. Determinism: the same test with a second PYTHONHASHSEED gives the same final hash.
- A newborn C1/C2 makes the test fail with a FINDING message for rpg-designer, not a silent pass. A C3 is a BLOCK.
- In reports, the natural-run row of the S9 cell still reads "UNTESTED" if its newborn_in_group is 0, whatever this test shows.

## Q-N4. Where it lives and its budget
- An integration test in the births PR, beside the fallback test.
- **Budget:** under 60 s at -n 1, measured and stated in the test's docstring. If it can't fit, it is marked slow, and the step report discloses the limit, with the runtime it needs.
- **It is a test, not a tool run**, so no sha approval is needed. It does need my design review in the PR: the set-up builder, the reachability guard and the detector import.
