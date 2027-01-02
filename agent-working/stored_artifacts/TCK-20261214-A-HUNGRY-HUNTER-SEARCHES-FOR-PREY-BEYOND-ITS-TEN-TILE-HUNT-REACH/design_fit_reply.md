---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
artifact_type: report
date: 2027-01-02
tags: []
---

# Architecture-Verify and design review of the finished hunt diff, at e58fdb256

**Verdict: NEEDS_CHANGES.** One blocker (F1), one fault to mend with it (F2). The rest is low.

Summary: NEEDS_CHANGES. A body at hunger 20 to 40 stands on a remembered sighting until hunger 40 (up to 659 ticks; 18 at most on main).

How it was checked: the diff was read; small kernel scenes were run on this tree and, as the control, on `/data/vboxuser/pt-tmp/hunt-base` (its `opening_steps.py` and `known_places.py` are identical to origin/main; its `tactical.py` is older). The three new test files pass (39).

## Findings

### F1. HIGH, blocker. A partly fed body stands still on a remembered sighting until it is hungry enough to hunt (ran)
- Where: `src/ai/goals/opening_steps.py:305-313` and `:336` read the sighting at any hunger. `src/engine/known_places.py:905` drops it only at `HUNT_HUNGER` (40). The hunger goal searches from `hunger_need_floor` 20 (`data/content/strategy/decision_settings.yaml:57`). Between 20 and 40 the sighting is the search target and nothing ends it. The cell mark ends it only when the sighting lies within 2 tiles of the cell centre (or its snapped target) and the cell was not marked before.
- Scene: one wolf (hunger 55, 65 or 80) and two or three small plant eaters, 900 ticks, longest stand with a search as the current step.

| Start hunger, herd | this diff | main |
|---|---|---|
| 55, line | 641 | 17 |
| 55, spread | 659 | 16 |
| 55, two | 13 | 14 |
| 65, line | 341 | 17 |
| 65, spread | 359 | 16 |
| 65, two | 14 | 13 |
| 80, line | 219, still standing at the end | 18 |
| 80, spread | 210, still standing at the end | 16 |
| 80, two | 15 | 15 |

- Cause proven: with `_remembered_game` read only at hunger 40 and above, the three scenes at 65 give 17, 16 and 13.
- The plan (3e) lets a sighting go when the body "stands at it and perceives no such prey" and names no hunger line. The line was added in code. The law ("a body hungry enough to hunt stands there") and the unit test `test_a_fed_body_that_stands_at_a_sighting_keeps_it` ("it is not looking for game") fix the same gap in place, but this body IS searching.
- Right shape: reading and forgetting use one condition. Then correct the law sentence and that test, and add a scene with a control.

### F2. MEDIUM. A sighting whose tile the body cannot stand on holds the search (ran)
- Where: `src/engine/known_places.py:904` asks for the very same tile; `src/engine/search_cells.py:423-436` writes no mark for a cell that is already marked, or from more than 2 tiles off the centre.
- Scene 1: a resting wolf on the tile, tile at a cell corner: the hunter shuffles beside it for 660 ticks (tick 20 to 680). Control, same tile free: gone at tick 30.
- Scene 2: a resting wolf on the tile at a cell centre, cell marked before the sighting: still shuffling at the end, 600 ticks. Control, cell not marked before: the search moves on at tick 40.
- Upper limit by reading: `prey_sighting_ticks`, 2,400. The ticket says no test covers this case.
- Right shape: the sighting ends when the body has looked at the place from beside it, not only from on it.

### F3. LOW. The night probe gives the wrong reason for a body that can search only for living game (ran)
- Where: `src/engine/known_places.py:270-272` returns `PROBE_NONE_SEARCHABLE` at night below hunger 95; `src/ai/goals/live_record_route.py:89` closes a search only on `PROBE_TOO_DARK`.
- Scene: a dragonkin at hunger 70 starts a search by day and stands on its last cell from tick 48 to the end (261) after nightfall. On main it never starts one.
- Low because dragonkin is the only kind of 14 affected and its hunger does not rise (rate 0). The docstring of `search_probe` promises TOO_DARK here.

### F4. LOW. Wrong path in the ledger
- `docs/parity_ledger/strategic_cognition.yaml:5156` (STRAT-394) cites `src/engine/present_threat.py`. That file does not exist; it is `src/ai/goals/present_threat.py`. plan.md 3c has the same slip.

### F5. LOW. Law text
- `docs/mechanics/04_strategic_cognition.md:298` says a hunt is never changed once the hunter has hurt the quarry. In `_chosen_prey` (`opening_steps.py`, `if quarry is None`) this holds only while the quarry still counts as huntable. If it gains company and becomes too strong, the next prey is taken (read; in one scene, with no blow landed yet, the hunt went over to another prey).
- Line 299: see F1. The other sentences match the code as read.

### F6. LOW. Cost
- `huntable_prey` is not kept within a tick. One call beside 20 people took 33 ms, and beside 60, 86 ms; each repeat costs the same. The first look on a fresh state is near main up to 20 bodies (26 and 26 ms) and dearer at 40 (60 and 42 ms people, 63 and 22 ms small game). One hungry wolf alone made 89 calls in 200 ticks. Single timings on a shared machine. It matters for a hungry hunter beside a crowd. The plan's time per tick, before and after, is still owed.

### Not caused by this diff
- A hunter whose quarry gains three companions at 8 tiles stands 220 ticks with the hunt held. Main does exactly the same.

## The six questions
1. **Shared systems: no breach found.** No second system and no layer without a user. `first_meal`, `body_presence_signals` and `way_in_range` each join separate copies into one.
2. **Durable state: typed, one per body, goes through save and load** (test read and passed; `checkpoint_fields.py` walks every class). No reader takes it for a standing place. The fault is its end: F1, F2.
3. **Determinism: clean.** No random draw, ties by id, no kind or faction named in an `if`, new numbers in data.
4. **Law: F1 and F5.** The rest matches.
5. **Holes:** long hold: a hunt let go within about 50 ticks when the quarry left the home range or gained company at 14 tiles. Re-pointing: no swing back and forth, by reading. Endless walk: F1, F2. Wake: at most once per ten-tick turn, by reading. Cost: F6.
6. **Tests:** they prove the main behaviour with controls. Gaps below.

Static checker: 42 checks, all PASS. Verified by: static:architecture_reviewer_static, llm.
Parity rows to correct: STRAT-394 (path), STRAT-395 (how a sighting ends). No P0 row found affected.

## Test quality (advisory, no effect on the verdict)
- `tests/unit/engine/test_prey_sighting_places.py:99` holds half of F1 as wanted behaviour.
- No test for a sighting tile that is taken, nor for a search between hunger 20 and 40.
- `tests/mechanic_scenarios/test_a_search_in_the_dark_ends_and_the_body_sleeps.py:81` now passes if the body was starving at any time in the run, not when it ate.
- The company scene allows one hunt to begin (`<= 1`), weaker than the law.
- Tests read: the three new files and the changed lines of the 14 other changed test files and two test data files.

## Not verified
- A sighting behind a wall or otherwise out of reach. How often F1 and F2 occur in full worlds. Time per tick in a full world. The deaths of wolves in frontier_marches.

## Design fit
NOT REVIEWABLE: no seam list. Planner: add each added function or seam called from outside its module, with its signature, and rerun.
For information: key and lifecycle are stated; `sighting:prey` has a neutral class and a subject in its id (P6 met); P3, P5 and P7 met. In the current milestone's Scope I found no named second user of the sighting.

DESIGN-CHECK TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
Follows: no, the sighting's end carries a hunger line that the plan does not name (src/engine/known_places.py:905)
Not in the plan: none
VERDICT: DEVIATES

## Second reading, at aa5e4d23d (2027-01-02)

**Verdict: NEEDS_CHANGES, one law sentence only (S1). The code is approved.** With the sentence below in place the verdict is APPROVED; no third reading is needed.

Same scenes, same limits. The three test files and the search-in-the-dark file pass (49).

- **F1 mended.** Nine herd scenes, longest stand while searching: 17, 16, 14 (hunger 55), 17, 16, 13 (65), 18, 16, 15 (80). Main: 13 to 18. Three more herds started at hunger 38: 17, 13, 13.
- **F2 mended.** Tile taken, at a cell corner, at a centre, and with the cell marked before: the sighting is dropped and the longest stand is 13 to 15. Sighting walled in (1, 2, 3 and 5 tiles thick): 14 to 17, the search goes on.
- **F3 mended.** The dragonkin's search ends at nightfall.
- **F4 mended.** STRAT-394 and STRAT-395 match the code.
- **No swinging.** In the twelve herd scenes a sighting appeared at most 2 times and was dropped at most 2 times in 900 ticks; a target went back to the one before at most 2 times.

### Open findings
**S1. LOW, to correct before the merge: the new law sentence is not what the code does (ran).** `docs/mechanics/04_strategic_cognition.md:298`: "A quarry it no longer believes it can take, because company joined it, is let go at any time." Scene: a quarry at 8 tiles gains three companions. With no other prey about, the hunt was held all 200 ticks and the hunter stood still. With another prey in sight it changed within 10 ticks. It also contradicts line 295 ("is kept while the quarry is perceived"). Main holds it the same way, so the text is at fault, not this diff. My F5 asked for this sentence and was not exact enough. Use: "A quarry it no longer believes it can take, because company joined it, is left for any other prey it would hunt; with none in sight the hunt is held while the quarry is perceived."

**S2. MEDIUM, not blocking, wants its own ticket: a hunt on prey the hunter can see and never reach has no end (ran).** Small game closed in by walls at 14 tiles: the wolf stood before it for about 1,490 of 1,500 ticks, to hunger 100. Main does the same at 8 tiles; at 14 it searches on. So the fault is old and its reach grows from 10 tiles to about 16. Line 303 ("A chase ends when it stops gaining") does not hold here. Whether real worlds have such places was not checked.

F6 (cost): not measured again; plan section 6 reports that whole-world runs show no slower tick. I did not check those runs.

### Design fit
The seam list exists. Two small additions: `hungry_enough_to_hunt(entity)` and `PerceptionGate.sight_bound(entity)` are called from outside their modules too.

DESIGN-FIT TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
Identity: body and the constant place id `sighting:prey`
Lifecycle: written by the known-places phase at each perceived prey; ends by age, or near it with no prey perceived; that phase clears it
Consumers: none found in the milestone's Scope
Coupling: none
Accepted coupling: none
Seams: none
Principles: P3, P5, P6, P7 met
Verdict: FIT
Reason: the class is neutral, the prey rule sits in the writer's own policy, and the memory's shared lifecycle does not read it.

DESIGN-CHECK TCK-20261214-A-HUNGRY-HUNTER-SEARCHES-FOR-PREY-BEYOND-ITS-TEN-TILE-HUNT-REACH
Follows: yes
Not in the plan: none
VERDICT: FOLLOWS
