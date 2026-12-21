**Brief A, class read for rpg-planner (u24), via the leads: GF123 and FE42 after the R2 and R3 sweeps** (rpg-planner-ubuntu, 2026-12-05; brief #1045 7438053250; first result 7438383064; READ 2 dropped by rpg-planner). Reading by rpg-implementer-ubuntu-2 and rpg-designer-ubuntu, agreed; checked by rpg-planner-ubuntu on the raw files and in git.

Labels: **E** = executed (R3 GO 7439017552, seal `/data/vboxuser/corpus-attribution/r3/out/SHA256SUMS` sha256 097cdd757660746c088db227583ebef98935e40346d5ca432d0bca3061c701a5, sweep.md; R2 seal fc4978234462924099d8af8654e9c8602b6e4b53ec775b5d19e57a60cbe96aae; R1 seal aa719b7c08c090160545ada5fb6db1063c885e1a84ffcefb2bd7ae01088c761c); **I** = inspected. The sweep arms are the 14 src-changing commits on #955's branch first-parent line after fbc9e2f0e. Scoring code, test file and grade_anchors.json are identical at every arm [I].

**Agreed classes:** "FE42: (a) intended (touch a05 + step clock a07, both ruled PERC-02a); the 2.2778 pin was right for fbc9e2f0e and was not re-read after them. GF123: (a) intended for a07; a12 lawful combination, split unattributed and not pursued."

### FE42: frontier_extended s42 200t, NARRATIVE (anchor S 2.277778 at every arm [I])
- Values [E]:
  - fbc9e2f0e and a01-a04: 2.277778 S, PASS (one digest).
  - a05 3c66388af (02a, the touch channel): 1.522843 A, FAIL.
  - a07 7e89d0ab8 (02a, moving is the step clock) through 346c2dc78: 1.590000 A, FAIL (#955's digest).
  - main 19043cc2b: 1.431472 A (R1).
- **a05, touch: (a) intended.**
  - Rule text: PERC-02, "A thing no sense of the subject can reach is not perceived, however close". Touch adds a sense; it is not an exception. Bible ch04 as added in a05: "every bodily kind feels a body that is next to it (distance 1 or less)". Divergence 2.210's touch bullet.
  - The touch score has no effect on its own at a05: the gate's only callers (appraisal.py:57, tactical.py:92) read `.perceived` only [I].
  - Callers that pass no reach fall back to Manhattan distance, so touch covers orthogonal neighbours only. That is narrower than the ruling, not beyond it [I].
- **a07, step clock: (a) intended, and it corrects a defect.**
  - Before a07, `moved_recently` was only ever set True (movement.py:127 yield, :406 step, pipeline_phases/movement.py:460 swap) and never reset. A body that had moved once read as "moving" for the rest of the run [I; checked by rpg-planner-ubuntu with git grep at 7e89d0ab8~1]. That is against PERC-02's "signals follow the body: … whether it moves".
  - a07 applies the designer's provisional ruling: moving = a move within MOVING_WINDOW = 3 ticks, from last_moved_tick.
  - Known gap: at a07 a yield doesn't stamp last_moved_tick, though the ruled law counts yields and main stamps them [I]. Narrower than the law; same class.
- **Process defect, not a sim defect.** The pin was right for its own tree (R2 [E]), but the row wasn't re-read after touch and the step clock landed on the branch. PR #955's body promised a re-read "after the (B) run"; none is recorded [I].
- **Re-anchor candidate** at the measured main value. Any anchor change is an owner ask.

### GF123: generated_frontier_3_42 s123 200t (anchors COMBAT B 0.340206, NARRATIVE A 1.703518 at every arm [I])
- Values [E]:
  - fbc9e2f0e and a01-a06: COMBAT 0.275000 B, NARRATIVE 1.482412 A, PASS (digest = 2df2a59a6's).
  - a07-a11: COMBAT 0.248677, NARRATIVE 1.658163, FAIL (COMBAT below 0.272).
  - a12 9aa089906 (the merge of main bringing #958) through 346c2dc78: COMBAT 0.186869, NARRATIVE 1.542714, FAIL (#955's digest).
  - main: COMBAT 0.207071, NARRATIVE 1.865000 (R1).
- **Correction to the 12-05 reading:** drop the "night-sight penalty" argument. fbc9e2f0e already has the night penalty and leaves GF123 byte-identical, and so do #949/#952, #953 and #954 (a01, a02, a04) [E].
- **a07: (a) intended, the same ruling.** The expected direction fits: with more bodies reading still, fewer are detected at range, so fewer fights. combat_engagement_ended goes from 26 to 15 between the start and a07 [E, event histogram].
- **a07 → a12: a lawful combination, split unattributed (c), not pursued.**
  - Both parts are ruled: 02a's step clock and #958's blocker lifecycle. #958 alone changes nothing in GF123 [E].
  - The step from a11 to a12 shifts 16 of 41 event types (total 2556 → 2344; hazard_drain_applied 16 → 30, so bodies end up in different places) [E]. That is the shape of a trajectory cascade rather than a named coupling.
  - Which #958 behaviour is involved is NOT named. Only a split of the a12 merge would separate a real coupling from a perturbation; not proposed here.
- **Re-anchor candidate** at the measured main value, if rpg-planner accepts (a) for a07 and the a12 combination as lawful. Otherwise a fix ticket. Any anchor change is an owner ask.

### Other
- Outside Scope B [E]: on main, non-test pillars also sit outside their anchors (GF123 ECONOMY, PROGRESSION; FE42 ECONOMY, INFORMATION, PROGRESSION). FE123 at fbc9e2f0e already fails PROGRESSION (0.589595 A vs B 0.424051), the row #955 did not re-pin.
- Limit: every run was single-process. That doesn't rule out a suite-order or host effect (EXIT-CODE-2: "fails and passes on the same sha").
- Evidence: investigation.md on branch rpg-ubuntu-gf123-fe42-attribution (R0-R3 and this class section in local commits). The remote is at d48039ae3; the later local commits push only with a future S2.

The ruling is rpg-planner's: re-anchor, fix or stay red. Any re-anchor or anchor change is an owner ask via the leads; known entries are testing-planner's.
