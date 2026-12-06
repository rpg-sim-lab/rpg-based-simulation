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


## Profile arm (v6; rpg-planner and the lead, before any run of it)

Question: where does the writer's +13% to +18% per tick over 5000 ticks (stage 2) go? One arm, FIX only, frontier_living_world s42, 5000 ticks, under cProfile; no masks and no per-tick hashing (they would
pollute the profile). Files: `known_places_profile_spy.py` (the arm), `known_places_profile_summary.py` (the reader), `known_places_profile_launch.sh` (the driver; tree check, STOP exit 17).
The reader prints SHARES, never absolute milliseconds (cProfile inflates them), and the un-profiled stage 2 ms/tick beside them as context.
**Buckets, named before the run (functions in src/engine/known_places.py unless stated; pstats names are the plain function name):**
- writer phase = `KnownPlacesPhase.apply` (cumulative).
- (a) scan = `perceive_places` + `arrival_places` (cumulative; they include the sense gate `PerceptionGate.can_perceive`, the spatial queries and the sign builders they call). Sub-line "of which signs" = `building_sign` + `node_sign` + `carcass_sign` (a part of (a), not added).
- (b) write = `remember_all` (cumulative; it calls `remember`: the per-key bound, replace by place_id, eviction).
- (c) canonical = `to_canonical_dict` of `KnownPlace` and `PlaceSign` (src/core/cognition.py, picked by line span of those two classes): cost the new field adds to every canonical dict. It runs in the kernel's hash path, OUTSIDE the phase, so it is charged to the tick, not to the phase.
Shares are of the total tick (cumulative of `Kernel.tick_once`) and of `fused_strategic_pass` (cumulative, a yardstick). Also printed: the top 25 functions by tottime overall, and the top 10 inside the writer (the functions
reachable from `KnownPlacesPhase.apply` by the profile's caller edges; a function shared with other callers is counted whole, so this is an upper bound).

## Behaviour-equality pair (v9; rpg-planner, before any run; kit change, S9 amended)

Question: did the fixes after da44fcff3 (write on substance with `known_place_refresh_ticks` 50, emit-only-when-non-empty canonical dict, split writer, compile-time region check) change what any body
does or remembers? Arms (sequential, frontier_living_world s42, 5000 ticks, one process at a time): **OLD** = da44fcff3, **NEW** = the head, **BASE** = main (cost only). Driver
`known_places_equality_launch.sh`; reader `known_places_equality_summary.py <old> <new> [<base>] [--selfcheck]`; the arm is the v8 spy plus `--places-out` and the doc key `unmasked_known_places_keys`
(`known_places_twin_spy.py.v8` kept). **Pre-registered rows (any STOP ends the stage and goes to rpg-planner; nothing is auto-excused):**
- E1 positions-and-actions trail equal on every tick; E2 masked hash (mask 1 and mask 2) equal at every checkpoint AND at the end (births are identical in both arms, so no pre-birth restriction);
  E3 the field-level diff of the two masked canonical documents has exactly 0 paths; E4 control 2: the mask removed exactly the keys present unmasked (OLD: every entity; NEW: exactly the entities with a
  non-empty known_places); E5 what each entity remembers, as a set of (place_id, place_kind, position, seen_state) with **last_seen_tick ignored** (it differs by design), equal for every entity;
  a difference is printed in full and judged by rpg-planner (a refresh window can change which place is evicted over K = 8 of one kind; the F4 max is printed beside it); E6 info only: ms/tick of the
  three arms and the percent differences (a single run per arm: a flag, not a verdict).
- `--selfcheck` (in memory): E5 must flag a dropped place and a changed seen_state, and must NOT flag a changed last_seen_tick alone.
- The tree check (exit 17) and the run-root redirect are as in v5. Nothing is deleted; the arms' run data go under `$OUT/runs` and join the S12 list.
- **v10 (rpg-planner):** NEW is the post-pin head (the head after the owner's edits), not ba6dbcd3e. The launcher's first step is a preflight, before any arm: `known_places_equality_summary.py --selfcheck-only` checks E5's comparison on a synthetic in-memory pair (drop a place and change a seen_state must flag; a changed last_seen_tick alone and an identical pair must not); STOP exit 11 on a failure. `--selfcheck` on the real arms stays. `.v9` copies kept.
