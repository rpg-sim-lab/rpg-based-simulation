---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING
artifact_type: investigation
tags: [cognition]
---

# Investigation — TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING

Tree: main `d09cf3f55`. Ticket read at `rpg-planner-after-1335` `0928254b6` (owner approved removal, #1093 8052869172). Everything below was read, not run. "Unverified" marks what was not read or cannot be known by reading. Deaths: see the ticket's own table (bodies 15, 18, 9, 12); nothing was measured here. graphify had no graph in this worktree, and the knowledge index is that of the main checkout, so the searches were `git grep`.

## Key findings

1. **`ProjectKind.STABILIZE` cannot be removed.** A checkpoint pickles the enum by value (`Enum.__reduce_ex__` returns `(cls, (value,))`, Python 3.12 and 3.13). Without the member, `pickle.loads` raises before any fill step can run. `check_schema` fingerprints dataclasses only, so it passes first. Ended records are kept in `projects`, so the member stays permanently. `GoalKind.REGION_STABILIZATION` can be removed.
2. **Removing the scorer orphans the whole `EventInterpreter`.** `compute_danger_urgency` is the only method with a production caller (no other `interpret_*` call in `src/` outside `events.py`). `registries/mechanisms.yaml` `event_interpretation` says `state: done` on that caller.
3. **Deleting the materialization test file fails an existing test** (mutation baseline) and breaks parity `test_path` citations, two of them P0.

## Current Behavior

- Scorer `src/ai/goals/region_stabilization_scorer.py:22-89`. It reads only the body's region. `urgency = min(1, (hazard-0.7)/0.3)` (`events.py:50-52`); `utility = urgency*100`; `raw_score = urgency*2.9`; `target_id = region.id`; `target_pos` = region centre; `proj_kind = STABILIZE`, `obj_kind = INVESTIGATE`. No faction, species, immunity or health check.
- Registration `src/ai/goals/__init__.py:7,29`.
- Winner floor `TIER5_WINNER_UTILITY_FLOOR = 20.0` (`src/core/active_goal_choice_trace.py:18`).
- Materialization `intelligence.py:1418-1452`: project `project_stabilize_<region>_t<tick>`, lock 10 ticks, score = raw (at most 2.9).
- Walk: the fused pass writes `navigation.target` from the objective's `target_position` (`intelligence.py`, "Redirection" block, about lines 538-575).
- Never ends by completion: no branch in the abandonment scan (`intelligence.py:1098-1250`; the comment at `:1194` says so).

## 1. Readers and writers

### Source

| Place | What | Verdict |
|---|---|---|
| `ai/goals/region_stabilization_scorer.py` | the scorer | go (file) |
| `ai/goals/__init__.py:7,29` | registration | go |
| `intelligence.py:1418-1452` | materialization branch | go |
| `intelligence.py:141-143, 1194-1197, 1493` | comments naming it | edit (AC1) |
| `core/strategic.py:187-193` | `GoalKind.REGION_STABILIZATION` | go, together with its activity row |
| `core/strategic.py:199-202, 661-663` | comments naming the goal / "a stabilization" | edit |
| `core/strategic.py:219-222` | `ProjectKind.STABILIZE` | **stays**, marked load-only (finding 1) |
| `core/strategic.py:127-134` | `DirectiveKind.STABILIZE` | stays (ruled) |
| `world_systems/events.py:35-52` | `compute_danger_urgency` | go; callers are the scorer (`:37`) and `interpret_regional_danger` |
| `world_systems/events.py:54-86` | `interpret_regional_danger` | go; no production caller, tests only. Its `danger` concern therefore has no live writer today |
| `events.py:12` docstring, rest of `EventInterpreter`, `systems/event_interpreter.py` re-export | scar, near-death, directive methods | stay (LEG-RPG-117 etc.); edit the docstring |
| `world_systems/intake.py:49-50` | `trauma` concern (dead ally) | stays; unrelated to regions |
| `ai/goals/occupation_change_scorer.py:15,36,72` | docstrings naming the scorer | edit (AC1) |
| `engine/need_pull.py` module docstring (about line 12) | lists `region_stabilization 100.0` | edit (ticket scope 3) |

Kind-generic code that keys on project kind, no edit needed: `_score_scale_max` (`intelligence.py:152`), `live_record_route.py`, `project_switch_rules.py`, `with_live_current_score`, `observability/divergence_episode.py:77` (value read), `tactical_objective.py` and `lodging.py` (only hunger and fatigue), API presenters (raw value; no string match in `src/api`), `replay/fingerprint.py:235`.

**`tactical.py` is not touched.** Its project-kind test is hunger/fatigue only (`:128`); an `INVESTIGATE` objective goes through the generic `_other_objective_step`.

`systems/social_systems/party.py:44-85`: a recruited follower copies the leader's objective kind and target as a goal, so a leader holding this goal gives followers an `investigate` candidate. No edit; it goes away with the source.

"regional_danger" in `domains/information`, `world_emergence`, `worldbuilding/schema.py`, `world/providers/information.py`, `data/worlds/*` (`knowledge_scopes`) is a different thing. Stays.

`simulation_quality/scorers/cognition.py:112` text "high regional danger" is about a concern, not this goal. Stays.

No hits in `config/` (only an unrelated comment) or `frontend/`.

### Data, tools, baselines, registry

| Place | Verdict |
|---|---|
| `data/content/strategy/activity_settings.yaml:23` | go. The loader requires the rows to equal `GoalKind` exactly (`content/activity_settings.py:48-53`), so row and member go in one commit |
| `tools/rpg_measure/goal_classes.json:11`, `three_view_render.py:19` | stay: they read old replays. The planner may drop `goal:region_stabilization` |
| `tools/test_architecture/rpg_gate_cognition_baseline/*.json` | report only, never fails (`rpg_gate_cognition.py` docstring). Shares for `stabilize` are about 0.21 (frontier_living_world) and 0.09 (crowded_frontier); the next daily report will post a change |
| `codebase/baselines/code_health_exceptions.jsonl:30-35` | rows for the deleted file: remove |
| `codebase/baselines/mypy_baseline.txt:1187-1192`, `pyrefly_baseline.json` (`events.py`) | one `ConcernState` str-kind row and some pyrefly rows go stale; confirm by running the gates (unverified) |
| `tests/architecture/tuning_literal_{allowlist,baseline}.yaml:387` | the `0.7` rows: remove |
| `tests/mutation/baselines/src_systems_social_appraisal_v1.json:25,71,131` | lists the materialization test file; `tests/unit/tools/test_mutation_baseline_records.py:36-37` asserts every listed file exists |
| `registries/mechanisms.yaml:3519-3540` `event_interpretation` | rewrite the comment and note; state is now orphan-like (finding 2). Exact state value and checker behaviour unverified |
| `tests/unit/tools/...mechanism_registry_completeness` pin | may move with a file removal (unverified) |

## Docs Requiring Update

- `docs/mechanics/04_strategic_cognition.md`: every place that lists the scorer or the goal, listed below.

Places in chapter 04:

1. `:98` "four `GoalKind` scorers" including `RegionStabilizationGoalScorer (... §2a below)`, and "the other three bespoke-materialization candidates". Becomes three and two.
2. `:115-155` section 2a, whole (the hazard formula, the live path, the reachability note, the pre-migration note). Replace with the ticket's two lines. LEG-RPG-116 has no live path afterwards.
3. `:311` "a `ProjectKind` project (an adventure route, a contract, a stabilization ...)". Drop "a stabilization".
4. `:324-326` excluded kinds list `REGION_STABILIZATION`.
5. `:334-336` "the three special branches".
6. `:863-865` `RegionStabilizationGoalScorer` as the third/fourth consumer of the 2.9 constant.
7. `:885-896` the whole "fourth consumer" paragraph; also "shared by three structurally unrelated raw-score domains" becomes two.

`docs/guidelines/intentional_divergences.md` (path: index line 38, section 2.43 at `:1258-1300`, mentions at `:1144-1200`, `:3687`) and the parity ledger are out of scope by the ticket (milestone); they are history until then. `docs/architecture/2026-08-11-adventure-as-cognition-strategy-subcomponent-design.md` and `2026-08-12-multi-step-persistent-planning-design.md` are dated design records and are not edited.

## 2. An old save with a running stabilize project

**Only load path:** `ScenarioCheckpointer.restore` (`engine/scenario_checkpoint.py:57-95`; API `api/routes/scenarios.py`). Header, `check_schema`, `pickle.loads`, `fill_missing_fields`, two checks. Nothing else reloads strategic state (replay chunks are not loaded back into state: unverified). The kind is stored as the enum, not a free string. An unknown value raises `ValueError` at unpickle, which the route turns into a 400.

**What is saved:** the project record (kind, status, score at most 2.9, `INVESTIGATE` objective with `target` = region id and `target_position` = centre), `current_project_id`, `current_objective_id`, `navigation.target` (the centre), and possibly `strategic.boredom` keyed by `ProjectKind.STABILIZE` (`intelligence.py:1058`; decays in `engine/apply.py:238`). The boredom key also needs the member.

**What still sees it after the scorer goes (no other change):**

- Current and ACTIVE: no completion branch matches it. The body keeps walking to the centre.
- It loses the slot to any other winner: its score is at most 2.9, the lock is long over, and a candidate needs only 20. It is then SUSPENDED.
- Suspended: `route_live_record` never matches it (no goal of that kind). The detour-completion branch (`intelligence.py:1083`) resumes the first SUSPENDED project of any kind, so it can come back. It ends after `SUSPENSION_TTL_TICKS = 200` (`SUSPENSION_EXPIRED`).
- While live it takes a `max_active_projects` slot; a new winner can be refused at the capacity gate unless it is an escalated need.
- A body with no other candidate at or above 20 holds it **for ever**. So doing nothing fails AC2.
- `divergence_episode` counts it as diverged work when a vague lead exists.
- A dead body's live records are already ended by `end_live_on_death`.

**Ways to end it:**

| Option | What | Cost |
|---|---|---|
| A (cleanest) | In `core/strategic.py`, have the expiry pass (`expire_suspended`, `:582`, or a sibling called by `suspension_expiry_update`) also `end_record` every live record of a retired kind (ACTIVE or SUSPENDED), ABANDONED, new `ProjectEnd` value such as `GOAL_RETIRED` | Goes through the authoritative update path. `suspension_expiry_update` (`intelligence.py:993`) already clears current project and objective when the current one is ABANDONED, and the view passed to the goal pass has it ended, so the body chooses in the same pass. Needs no new lines in `intelligence.py`. Costs: a permanent per-pass check; `test_project_end_record.py:49` pins the `ProjectEnd` set and must be updated; AC1 wording (the code names the retired kind, as load compatibility) |
| B | A post-unpickle step beside `check_group_counter` | Runs once, only on load; matches AC1 literally. But it edits frozen records and `current_project_id` with `object.__setattr__`, widens `checkpoint_fields` beyond "fill a missing field", bypasses the apply path, changes the restored state hash, and still needs a `ProjectEnd` value or an untyped ABANDONED |
| C | Nothing; rely on losing the switch and the TTL | Fails AC2 for a body with no other winner |
| D | Remove the member and map it in `_missing_` or a custom unpickler | Loads the record under a false kind. Not advised |

No existing `ProjectEnd` value is truthful here (`strategic.py:39-59`).

**Left over under A or B:** `navigation.target` still points at the centre. The next choice overwrites it when its objective has a point; with an entity-typed or no objective, the body may finish the walk once. A `target_clear` would prevent that. Whether tactics keeps walking a stored target with no project is unverified.

**How the body then gets a goal:** the ordinary goal pass (`GoalRegistry.get_all_scores`), in the same call under A.

## 3. What the scorer emits, and the scenario

Emits: see Current Behavior. At hazard 1.0 or more: utility 100 before routine and role boosts, time of day (`active 1.0, rest 0.2`: at deep rest it is exactly 20), and boredom.

**Facts needed:**

- Default flags, real kernel: `tests/helpers/scenario.py::run_scenario` (`:91`) with `DEFAULT_FLAGS` and the pinned governor; `run_with_control` (`:139`). Scripted-state example: `tests/mechanic_scenarios/test_hazard_same_tick_death_attribution.py` (`V2EntityBuilder`, `RegionState`, `AuthoritativeState`).
- Run in active hours, so the time factor does not hide the goal.
- Townsperson: faction `town_council` (no `hazard_immunities` entry in `data/content/social/factions.yaml`), in a hazard above 1.0. Real model: `highland_traverse` `mountain_pass_zone`, bounds (80,80)-(120,120), 2.5 PHYSICAL, centre (100,100). Start off-centre. Ordinary business whose utility is below 100 and at least 20, for example harvesting a node the body already knows (`scorers.py`, `HarvestScorer`; knowledge is per body), placed away from the centre.
- Goblin: `frontier_living_world` `goblin_camp_edge`, bounds (106,34)-(114,42), 3.0 NATURAL_TERRAIN, centre (110,38). **`goblin_warband` is immune to NATURAL_TERRAIN** (`factions.yaml:54`), so the land does not hurt it; the walk happens anyway. Give it the faction explicitly and a start away from (110,38), with no hostile in view.
- **Control:** "the same scene before the change". `control_rule_off` cannot switch a deleted scorer back on, so the control has to be run on the pre-change tree and its result recorded, or the scenario written first and its control assertions replaced. The planner should decide which.

**What each does instead (from the code; the run must confirm it):**

- Townsperson: the next winner at or above 20, here the harvest; a pressing hunger or sleep need would outrank it.
- Goblin with no needs, no hostile and no known node: town return is `(sleep+hunger)/2` plus inventory and wound terms (about 0), social is a flat 10, combat engage is 0. So probably **no project at all**: it stays or does whatever tactics does by default. Which movement that is was not read (unverified). Note that with needs, town return targets the town centre for a goblin too (`scorers.py:192-211`, no faction check).

## 4. Tests that rest on the goal or the helpers

| Test | Was to prove | Verdict |
|---|---|---|
| `tests/unit/ai/goals/test_region_stabilization_goal_scorer.py` (all) | scorer registration, fields, calibration | remove |
| `tests/unit/strategic/test_region_stabilization_materialization.py`: wins with no current, raw score, enum kind, target resolvable, shared 2.9 scale, never resumed | this goal's branch | remove |
| same file, `test_high_lock_current_project_retains...` and `..._interrupts_locked_current_project` | the lock-bypass gate for a `ProjectKind` candidate (STRAT-186) | the law outlives the goal: check `test_score_normalization.py` and `test_social_contract_materialization.py` cover it (unverified); if not, use `SOCIAL_CONTRACT` as the example |
| `tests/unit/strategic/test_event_interpretation.py::TestStrategicPivotOnDanger` (4) | LEG-RPG-116 concern and pivot | remove; scar and directive classes stay. **STRAT-066 and STRAT-131 (P0) cite `test_project_pivot_when_urgency_exceeds_resistance`** |
| `test_enum_drift.py:36-76` | the two new members, no collision, tie-break order | remove the goal ones; keep one that `ProjectKind("stabilize")` still resolves, as the load guard |
| `tests/unit/engine/test_need_pull.py:15,44-53` | need pull beats ordinary goals | keep; rename `STABILIZE_CEILING`/"stabilization". Mild-need example: harvesting (95); pressing need already compares with `resolve_blocker` 103.8. Docstring `:4` |
| `tests/unit/ai/test_starving_search.py:186` | search beats ordinary goals | docstring only |
| `tests/unit/strategic/test_committed_intention_materialization.py:11,199` | epic kinds are not materialized | docstring only |
| `tests/unit/strategic/test_occupation_change_scorer.py:7` | score scale | docstring only |
| `tests/architecture/test_adventure_route_score_max_unchanged.py:28` | 2.9 unchanged | message only |
| `tests/tools/test_cognition_metrics.py:103-121` | metric classing of replay strings | keep; synthetic data |
| `tests/fixtures/review_record/frontier_living_world_42.jsonl` (20 lines with `stabilize`) | record format | read as a stored file by `test_review_record.py:33`; stays (whether any test regenerates and compares it is unverified) |

No scenario or integration test under `tests/mechanic_scenarios` or `tests/integration` names the goal. Tests that happen to stand in a region with hazard above 0.76 could change behaviour without naming it; only a run shows that.

## Parity Ledger Overlap

`strategic_cognition.yaml`: STRAT-255 (the scorer; `test_path` points at the materialization file, evidence at the scorer), STRAT-066 (P0, legacy_verified), STRAT-131 (P0, legacy_verified), STRAT-067 (P0, scar detection; unaffected, `test_path: null`), STRAT-289 (`support_boundary` lists the kind), STRAT-254 (shares the constant). `infrastructure.yaml:3248, 3274` mention it in passing. The ticket defers rows to the milestone; whether a CI or close check rejects a `test_path` that no longer exists in the meantime is unverified and should be checked before deleting the files.

## Prior Work

`TCK-20260811-REGION-STABILIZATION-GOAL-SCORER` added all of it (divergence 2.43, STRAT-255). `TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS` covers the kind mismatch. The hungry-hunter ticket is rechecked afterwards (ticket scope 4).

## Risks and Open Questions

- Which way ends an old project (A or B), and does A's per-pass check satisfy AC1's "apart from loading an old save"?
- AC1 and scope 1 ("remove the goal and project kinds if nothing else uses them"): the project kind must stay (finding 1).
- STRAT-066/131/255 citations and the mutation baseline entry: the ticket defers parity rows, but deleting the files affects them now. Edit the mutation baseline list in this change.
- How the control arm is produced (section 3).
- `event_interpretation` mechanism state.

## Anti-Drift Hazards

- **`intelligence.py` ceiling:** `code_health_exceptions.jsonl:3069` sets 1571; the file is 1570 lines. Removing the branch frees about 35.
- **PR #1334** (`finished-goal`, also 1570 lines there): it edits the import block (one import at about `:19`, one after `:132`), the fused pass at about `:498-508`, and `evaluate_strategic_intent_with_expiry` at about `:975-989`. This ticket edits `:141-143`, `:1194-1197`, `:1418-1452`, `:1493`. No shared hunk. The nearest pair is the import at `:134` and the comment at `:141-143`, about seven lines apart. Under option A do not edit `:975-1007`. Both PRs edit mechanics chapter 04 and divergences or the mechanism registry, so expect a merge check there.
- Do not remove `DirectiveKind.STABILIZE`, the `trauma` concern, `interpret_scar_detection`, or the 2.9 constant.
- Do not add a replacement goal. Natives drifting from home is a finding for rpg-designer.
- Do not claim the land deaths stop (AC4).
