---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT

Tree: `region-stabilization` at `8818da31e`. Everything was read, not run. graphify had no graph in this worktree and the knowledge index is that of the main checkout, so code searches were `grep`.

## Key findings

1. **The defect is still live**, but the ticket is partly stale.
   - Lines: the default is `src/core/state.py:1255` (not :1345). `CombatRetreatScorer` uses it at `src/ai/goals/scorers.py:317-321`.
   - `RecoverScorer` no longer reads `town_center` (TCK-20261117; `scorers.py:325-345`). `FatigueScorer` rests in place too. Drop both from Scope item 2.
   - The retreat now needs `present_threat_to` (`scorers.py:305`), so low hp alone no longer aims anywhere.
2. **The premise "only a test fixture lacks a town" is wrong.** 5 of 24 committed resolved worlds have no `type: town` region: `dungeon_crawl`, `highland_traverse`, `mechanic_scenario_combat_judgement_withdrawal`, `quest_dense_frontier`, `wilderness_survival`. The first, second, fourth and fifth have SimQ grade anchors. The ticket's claim holds only for the three worlds it names.
3. `highland_traverse` has a `hometown` region of type `settlement` at (170,80)-(210,120) (`data/content/world_modules/settled_quarter.yaml:11-16`). It gets no `town_tiles` and no centre (`compiler.py:561`, `:628-633`), so its bodies are sent to (0,0), outside every region.
4. So a world with no town **is already a valid world**. Assembly cannot refuse it without breaking committed worlds.

## Writers

| Site | What |
|---|---|
| `src/core/state.py:1255` | default `(0.0, 0.0)` |
| `src/worldbuilding/compiler.py:624-633`, `:936` | centre of the first `type=="town"` region, else `(0.0, 0.0)` |
| `src/engine/apply.py:529`, `src/engine/executor.py:331` | copy (state; worker packet) |
| `src/core/worker_protocol.py:107` | worker packet default `(0.0, 0.0)` |

No `StateUpdate` field changes it.

## Readers that can aim a body at the default

| Site | How |
|---|---|
| `scorers.py:211` `TownScorer` | TOWN_RETURN `target_pos`; no check at all, and utility grows with hunger, sleep, bag and wounds |
| `scorers.py:317-321` `CombatRetreatScorer` | COMBAT_RETREAT `target_pos` under a present threat. The same point is the arrival test that ends the project (`entity_target_objective.py:116-118`) |
| `scorers.py:378` `ResolveBlockerScorer` | fallback when the blocker names no place; utility 80 |
| `adventure_scorer.py:259`, `:267` | RECOVER with no inn, and ASK_INFORMATION |
| `intelligence.py:302`, `:560` | regroup: `nearest_town_tile(...) or state.town_center`; needs a carried item. Both already guard `town_target and` |
| `redirection.py:139` | same fallback, **no** `None` guard |
| `tactical_objective.py` resolver (`tactical.py:835-850` docstring) and `intelligence`/`redirection` active-objective step | walk the stored `target_position` |

## Other readers (do not aim a body)

- `navigation.py:36`, `:96` and `movement.py:352`: flow field, only when the target already equals `town_center` and is over 50 tiles away.
- `search_cells.py:405-407`: a body within 1 tile of the value marks that cell as swept, so a town-less body near the origin marks a false arrival.
- `scheduler.py:56`: LOD focus point. In a town-less world level of detail is measured from the origin. `lod.py:34` returns full frequency for an empty list.
- `home_storage.py:20`, `:65` and `town_navigation.py:34` (`is_in_town`): treat the value as a town. `grep` found no caller of either outside their own modules.
- `checkpoint.py:235`: canonical hash. `world/regions.py:45` has its own parameter default and is not fed from state (no caller passes state found).

Nearby origin guards `position != (0.0, 0.0)` (`intelligence.py:304`, `:557`) are a separate use of the same coordinate and are left alone.

## What a town-less world should do (proposal, needs the designer's call)

- `town_center: Optional[Tuple[float, float]] = None`. Absence is typed, and an explicit `(0.0, 0.0)` stays a real coordinate (flow and unit tests use it).
- Town-directed goals score zero; fallbacks set no target (MOV-03, `docs/engine/contracts/tactical_contract.md` section 4: hold, never a sentinel).
- Retreat: the goal scores zero. The tactical flights still flee through `retreat_destination` (divergence 2.66), which already excludes "nearest settlement". Giving the goal that derived point is the alternative, and a bigger change.
- A `town_tiles`-based "has town" test (as `town_resolution.py:60`) was considered: it keeps the field type but breaks hand-built states that set a centre without tiles, and leaves the sentinel in the state.

## Existing tests resting on the default

Not run, so this list is from reading; implicit reliance can only be measured by running.

- Pins the defect: `tests/unit/strategic/test_fused_strategic_pass_fast_path_characterisation.py:193-198` (`..._default_town_center_sentinel_is_a_valid_regroup_target`, names this ticket). It passes `(0.0, 0.0)` explicitly, as does the differential row at `:260`, so under `Optional` it stays green and must be rewritten to pass `None`.
- Pins SUB-387's fallback: `docs/parity_ledger/substrate.yaml` text only; its test (`test_world_compiler.py:568`) covers the town case.
- About 30 test files pass `town_center=(0, 0)` explicitly (`tests/unit/domains/`, `tests/integration/`, `tests/perf/`): unaffected.
- At risk: tests that build `AuthoritativeState` with no centre and expect a town or retreat goal, among them the `lodging_kernel` users (4 files), `src/perf/scenarios.py` states, and `test_expanded_goals.py` cases using `base_state`.
- `tests/unit/worldassembly/test_corpus_diversity.py:415-432`: the `highland_traverse` population floor was set on behaviour that walked to a centre; this world now has none. May move.

## Save compatibility

- A scenario checkpoint is a pickle; the schema check does not see changed types or defaults (`checkpoint_schema.py:7`), so old files load.
- An old town-less checkpoint holds `(0.0, 0.0)` and keeps the old behaviour. It cannot be told apart from an explicit origin except by also reading `town_tiles`.
- A saved COMBAT_RETREAT or TOWN_RETURN objective keeps its stored `(0,0)` point until it ends.
- The canonical hash of a town-less state changes (`[0.0,0.0]` to `null`); towns are unchanged.

## Docs that must change if implemented as proposed

`docs/mechanics/06_worldbuilding_foundation.md` (Town Center Derivation), `docs/world/compiler_contract.md:87`, `docs/parity_ledger/substrate.yaml` (SUB-387), `docs/guidelines/intentional_divergences.md` (new entry, class Bug Fix). Candidates: `docs/mechanics/04_strategic_cognition.md`, `docs/engine/contracts/tactical_contract.md` section 7. `tools/gate_checks/docs_search.py` was not run (no Python allowed).

## Risks

- Behaviour changes in 5 worlds, so SimQ anchors and population floors may move. This needs runs and a host slot.
- TOWN_RETURN also wins in town-less worlds for hunger and sleep. Removing it changes what those bodies do next; not predicted here.
- Related: TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN (same scorer, do not merge the two).
- The ticket says dispatch needs an owner yes, and its one acceptance criterion requires the designer's call before code.
