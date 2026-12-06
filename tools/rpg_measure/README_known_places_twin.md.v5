# Known-places twin-hash kit (M1 item 4 S1)

Ticket: TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES. NOT RUN by its author; it needs an S9 record on #1045 and rpg-planner's HOST GO.

Proof P1: the canonical state hash of the S1 tree with `known_places` masked equals main (27ebb86b8) on three gate worlds x seed 42 x 5000 ticks, tick by tick for positions and actions, and
every 100 ticks for the masked hash. The worlds and the tick count are item 3's own job (evidence/3b-perceived-decisions-kit af253219b, tools/rpg_measure/perceived_decisions_launch.sh line 19:
`CELLS="crowded_frontier:42:5000 frontier_living_world:42:5000 urban_political:42:5000"`); the BASE-and-FIX archive pattern and the busy gate follow that launcher.
v4 (rpg-planner, before any run of it): the arm redirects the kernel's `data/runs/<id>` to `--run-root` (outside the trees; the 3b kit's redirect), run ids are distinct per arm, the launcher checks each
frozen tree before and after every arm (data/runs names, __pycache__ count, any file newer than the arm's start) and STOPS (exit 17) if it changed, the reader mutant swaps in a new state, and the P3 detail
row lists every subject in a region type that is NOT a settlement and knows >= 1 place at t0, with the rule(s) that could have granted each place.
Control 4 (v4, no simulation; known_places_twin_mask_control.py): on the plain FIX arm's canonical data a synthetic entity with an id outside the t0 set and a navigation.home_position is injected; mask 2 must null
it and mask 1 must not; the expected-set rule must accept its path and reject the same key on a t0 id and a spatial home_base path. **Mask 2 and the expected set are NOT exercised by the 300-tick stage 1 (0 births);
their first real exercise is stage 2 on frontier_living_world, 5000 ticks (the slice 0 note's 7 late spiders); the births count is printed there.**
Limit (kept from v2): control 3 proves the comparison can SEE a moved body, not that every possible reader would be seen.

v2 (rpg-planner, before any run): P1b has two masks. MASK 1 (`known_places` only) is the reported one and must be equal at every checkpoint before the first birth. MASK 2 = mask 1 plus
`home_position` set to None under every entity whose id is not in BASE's t0 set; it must be equal at EVERY checkpoint. P1c (the field-level diff at the end) stays the authority on what moved.
The pre-registered set applies on ALL three worlds (`--expect-births` everywhere); the birth count per world is printed.
Pre-registered (rpg-planner): the only differences allowed are the home position of entities born after t0 (`entities/<id>/navigation/home_position`); anything else is a
STOP. The mask is never widened.

Files: `known_places_twin_spy.py` (one arm), `known_places_twin_summary.py` (the reader), `known_places_twin_launch.sh` (the driver, STAGE=controls or proof).

Preflight controls (STAGE=controls, frontier_living_world s42, 300 ticks):
1. the mask is real: the FIX unmasked final hash differs from the masked one and some entity holds a place;
2. the mask is exactly one key: one path shape removed, one key per entity holding the field, BASE removes none;
3. a reader mutant breaks P1: `--mutant reader` steps entities that hold a place; the twin comparison must then FAIL.

Other rows printed from the same runs: P2 (F4: never more than K = 8 places of one kind in one entity, sampled every tick), P3 (t0 counts per place kind and per region type of the subject, compiler path only;
newborn rows separately, with home and leash), P4 (ms per tick of each arm; the difference is the cost of the writer).
