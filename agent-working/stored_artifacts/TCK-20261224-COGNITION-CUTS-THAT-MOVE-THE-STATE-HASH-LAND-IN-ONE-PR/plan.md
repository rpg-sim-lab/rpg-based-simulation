---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
artifact_type: plan
date: 2026-12-29
tags: [cognition, feature-flags]
---

# Implementation Plan — TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR

## Summary

Delete the dormant cognition flags, records and fields in eight commits, then docs and proof. First the checkpoint reader learns to skip declared removals. Then each commit deletes one group with its hash keys, tests, allowlist rows and declared names. The hash scheme goes from v5 to v6; a second pull request would need v7 (see "Hash scheme and pull requests"). Steps 6 to 8 wait for the trust ticket, and the habit cut also waits for the tie rule and skills tickets. No behaviour changes in default worlds. The only stored values lost are the marriage tick and the last outcome of a trusted source.

Item ids and evidence: `investigation.md` in this folder. Test names: `test_plan.md`.

## Rules for every step

1. Line numbers are from commit b3dd0233d6. Find the code by name if they have moved.
2. "Declare" means: add the removed field to `REMOVED_FIELDS`, or the removed class to `REMOVED_CLASSES`, in `src/engine/checkpoint_schema.py`. Keys are `<module>.<qualname>`. A class whose fields shrink and which stays goes in the first; a deleted class goes in the second.
3. Hash checks in the same commit: `tests/unit/engine/canonical_reference.py` (strategic and social keys only), `_v5_form` and `FIXTURE_DIGEST_V6` in `test_proof_digest_contract.py` (`_v6_form` and `FIXTURE_DIGEST_V7` if the scheme is v7). The v5 digest must keep coming out of `_v5_form`. If it does not, STOP: something other than the fields moved.
4. After deleting a class, remove its unused imports. Leave no comment saying that something was removed.
5. Allowlists and baselines only shrink: delete the row of the deleted thing. If a gate asks for a higher number or a new row, STOP and report it.
6. `ENABLE_*` cuts also remove: the entry and its comment in `src/domains/optimization/feature_flags.py`, the row in `docs/guides/feature_flags.md`, the row in `src/engine/access_audit/report.py` and `declarations.py`, then `python3 tools/perf/phase_inventory.py --format json > docs/performance/phase_inventory.json` and the same with `md`.
7. A pipeline block is cut whole: comment, `t_start`, imports, `run_phase`, `costs[...]` line. In steps 2, 3 and 8 this turns `tests/unit/kernel/test_live_signal_golden.py` red. Re-record it in the same commit (`GOLDEN_RECORD=<path to the golden> pytest tests/unit/kernel/test_live_signal_golden.py`) and read the diff: only the `skip_*` keys of the removed phases and cost figures may change. If a `mode` value changes, STOP.
8. Commit subject: `TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR: <what>`. One commit per step.
9. A mechanism id goes in the commit that deletes its symbol: its row in `registries/mechanisms.yaml`, every `depends_on` that names it, and its rows in these tool files (a card or node may not name an unknown id: the generators raise and `test_mechanism_wiring_map_classdef.py` fails). The card stays in the page and becomes unmapped.

| Step | Id | `tools/mechanism_registry/` rows |
|---|---|---|
| 2 | `temporal_pressure` | `mechanism_atlas_card_mapping.py:63`, `mechanism_capabilities_card_mapping.py:192` |
| 2 | `causal_spatial_memory` | `mechanism_atlas_card_mapping.py:68`, `mechanism_capabilities_card_mapping.py:199-200`, `mechanism_wiring_map_classdef.py:50` |
| 3 | `role_model_imitation` | none |
| 4 | `declared_cognition_schema` | `mechanism_atlas_card_mapping.py:57`, `mechanism_capabilities_card_mapping.py:185` |
| 5 | `perception` | `mechanism_atlas_card_mapping.py:58`, `mechanism_capabilities_card_mapping.py:186`, `mechanism_wiring_map_classdef.py:47`; and the entry in `docs/engine/capability_registry.yaml:76-81` |
| 7 | `commitment_betrayal` | `mechanism_atlas_card_mapping.py:62`, `mechanism_capabilities_card_mapping.py:191`, `mechanism_wiring_map_classdef.py:70` |

## Worker runs (at most 90 minutes each, one commit per step)

| Run | Steps | Starts after | src files |
|---|---|---|---|
| 1 | 1, 2 | nothing | engine/{checkpoint_schema,scenario_checkpoint,checkpoint,pipeline,phase_graph}.py, engine/access_audit/{report,declarations}.py, domains/{memory,time}/ (deleted), domains/adventure/{scoring,schema}.py, domains/optimization/feature_flags.py, core/cognition.py, perf/benchmark_record.py; comments only in engine/known_places.py, engine/pipeline_phases/{movement,actions}.py, domains/combat_engagement/phase.py, domains/world_emergence/schema.py, core/cognition_write.py |
| 2 | 3, 4, 5 | run 1 | strategy/role_model_{phase,imitation}.py (deleted), domains/perception/ (deleted), engine/{checkpoint_schema,pipeline}.py, engine/access_audit/{report,declarations}.py, domains/optimization/feature_flags.py, core/cognition.py, domains/fame/legend.py; comments only in core/cognition_write.py, systems/lifecycle_systems/lifecycle.py, domains/combat_engagement/phase.py |
| 3 | 6, 7 | run 2 and the trust ticket merged | core/{strategic,canonical_strata,builder,state}.py, core/models/social.py, core/update_models/{strategic,social}.py, engine/{checkpoint_schema,patches}.py, engine/pipeline_phases/capacity_enforcement.py, engine/domain/core_actions.py, systems/strategic_systems/{belief,detour,cognition_export}.py, systems/social_systems/{appraisal,relationships,memory}.py, domains/information/trust.py, strategy/cognition_capacity.py, observability/cognition/{schema,diff_builder,feature_extractor}.py, observability/reporting/run_report.py; comments only in systems/strategic_systems/intelligence.py; engine/checkpoint.py and perf/benchmark_record.py only if the scheme is v7 |
| 4 | 8, 9 | run 3, and the tie rule and skills tickets merged | engine/{checkpoint_schema,tactical,movement,pipeline}.py, engine/decision/decide.py, engine/access_audit/{report,declarations}.py, domains/emotion/{habit_phase,habit_service}.py (deleted), domains/emotion/__init__.py, domains/optimization/feature_flags.py, core/cognition.py; then docs, registry text and the proof script |

If run 3 nears 90 minutes, stop after the commit of step 6.

**Overlap.** The trust ticket (TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER) edits `relationships.py`, `update_models/social.py`, `social_systems/appraisal.py` and `tactical.py`: files of steps 6, 7 and 8. The tie rule and skills tickets edit `tactical.py` and `decide.py`: step 8. Runs 1 and 2 share no file with these three. Before runs 3 and 4, merge main and find the code by name again.

## Hash scheme and pull requests

The rule in `src/engine/checkpoint.py:18-29`: a version names one set of keys, and once keys leave, the version changes. So the scheme depends on what is on main.

| Shape | Scheme |
|---|---|
| One pull request, steps 1 to 9 | v6 for all. Only the fixture digest changes between commits. |
| Part A = steps 1 to 5, merged first; Part B = steps 6 to 9 | Part A sets v6. **Part B needs v7**, set in step 6: v6 digests exist on main by then, and two key sets may not share a name. |

**Runs 1 and 2 may land as their own pull request (Part A).** The planner accepts two moves if each part is proven the same way. **This still needs the owner's word:** the approval says "The state hash may change once for these cuts, in one PR" (#1093 8026826158, item 7), and the ticket repeats it. Without that word the work stays one pull request under v6. Runs 1 and 2 are the same in both shapes, so they do not wait for the answer.

For v7, step 6 also does what step 2 did for v6: constant and comment line, `HashScheme.FLAT_SHA256_V7`, `FIXTURE_DIGEST_V7`, `_v6_form` (puts Part B's keys back and must give `FIXTURE_DIGEST_V6`), `_v5_form` built on `_v6_form`, and the scheme names in test_plan section 3.

What each part removes from the hash (Part A's pull request also carries its share of step 9: its docs, its ledger row, the divergence entry and its proof):

| Part | Keys |
|---|---|
| A | `cognition.subjective.{perception,risk,time}`, `cognition.memory.{experience,causal,social}`, `cognition.memory.spatial.{visited_regions_count,home_base}`, `cognition.motivation.{ambition,moral}`, `cognition.relationships.{private_trust_count,betrayal_records_count}`, `cognition.role_model` |
| B | `cognition.memory.habit`, `strategic.{candidate_zones,hypotheses}`, `strategic.marriages.*.married_tick`, `strategic.source_trust.*.last_outcome`, `social.{debt_history,fear_history,salience_history,place_attachment,betrayal_records}` |

## Steps

### Step 1 — The checkpoint reader skips declared removals
**Files:** `src/engine/checkpoint_schema.py`, `src/engine/scenario_checkpoint.py:88-89`, `tools/rpg_measure/goal_baseline_common.py:92-93`, `tests/unit/engine/test_checkpoint_schema.py`.

**Change:** add two tables, empty in this commit, and one function. This form was tried on stand-in classes (cycles, shared objects, a missing appended field, saving again):

```python
# Fields and classes that no longer exist. A checkpoint that holds them still loads: their values are dropped. Anything not named here stays refused.
# Pure removals only: a removed field whose value must live on in another field (the per-person card) needs a converter in ``set_state``, added with that change.
REMOVED_FIELDS: Dict[str, Tuple[str, ...]] = {}
REMOVED_CLASSES: FrozenSet[str] = frozenset()


class _Discarded:
    """Stands in for a removed class while an old checkpoint is read; the field that held it is dropped."""
    def __new__(cls, *args: Any, **kwargs: Any) -> "_Discarded":
        return object.__new__(cls)
    def __init__(self, *args: Any, **kwargs: Any) -> None: ...
    def __setstate__(self, state: Any) -> None: ...


def _reader_of(cls: type, saved: List[str], removed: Tuple[str, ...]) -> type:
    """A subclass that fills ``cls`` by the SAVED field order without the removed names, then becomes a plain ``cls``."""
    def set_state(self: Any, values: Any) -> None:
        if not isinstance(values, list):  # only a frozen, slotted dataclass saves its fields as a plain list
            raise CheckpointSchemaError(f"checkpoint refused: {cls.__qualname__} lost fields, but its saved values are not a field list")
        for name, value in zip(saved, values, strict=True):
            if name not in removed:
                object.__setattr__(self, name, value)
        object.__setattr__(self, "__class__", cls)
    return type(cls.__name__, (cls,), {"__slots__": (), "__setstate__": set_state})


class _Unpickler(pickle.Unpickler):
    def __init__(self, file: BinaryIO, schema: Dict[str, List[str]]) -> None:
        super().__init__(file)
        self._schema, self._readers = schema, {}
    def find_class(self, module: str, name: str) -> Any:
        key = f"{module}.{name}"
        if key in REMOVED_CLASSES:
            return _Discarded
        cls = super().find_class(module, name)
        removed = REMOVED_FIELDS.get(key)
        if removed is None or key not in self._schema:
            return cls
        saved = _renamed(cls, self._schema[key], FIELD_RULES)
        if not set(removed) & set(saved):
            return cls
        return self._readers.setdefault(key, _reader_of(cls, saved, removed))


def load_payload(payload: bytes, schema: Dict[str, List[str]]) -> Any:
    """The state of a checkpoint whose ``schema`` passed ``check_schema``. The entities' cached dicts are reset: a saved one may hold keys that are gone.
    The reset covers bodies only: components, groups and guilds have a ``_canonical_cache`` too, and a removal inside such a record must reset its cache as well."""
    state = _Unpickler(io.BytesIO(payload), schema).load()
    for entity in state.entities.values():
        object.__setattr__(entity, "_canonical_cache", None)
        object.__setattr__(entity, "_readonly_cache", None)
    return state
```

In `check_schema`, before `_resolve`: skip a key in `REMOVED_CLASSES`. In `_change`, right after `old = _renamed(...)`: drop the names in `REMOVED_FIELDS.get(f"{cls.__module__}.{cls.__qualname__}", ())` from `old`. Both places rename first and drop second, so a class with a declared rename and a removed field passes the check and loads; `REMOVED_FIELDS` holds a field's last name. Everything after that is unchanged, so an old list without its tail is still accepted as an append with a fill rule. Both loaders keep their order: `check_schema`, then `load_payload(f.read(), header["schema"])` in place of `pickle.loads`, then `fill_missing_fields` and the other checks. Update the module docstring (:3-9).

**Do NOT touch:** `FIELD_RULES`, `fill_missing_fields`, the header format, the refusal of undeclared names, `_resolve`'s limit to `src` modules.

**Verify:** `test_checkpoint_schema.py` with the six new tests of test_plan section 3. Its `no_loads` fixture patches `pickle.loads`, which is no longer called: point it at `load_payload` as imported in `scenario_checkpoint`. The restore route's refusal tests stay green unchanged.

### Step 2 — Memory update, its records and the time model (F5, P17, P19, P21); scheme v6
**Files:** delete `src/domains/memory/` and `src/domains/time/`. Edit `src/engine/pipeline.py`, `phase_graph.py:70`, `access_audit/{report,declarations}.py`, `feature_flags.py`, `src/domains/adventure/scoring.py`, `adventure/schema.py:72`, `src/core/cognition.py`, `src/engine/checkpoint.py:20-30`, `src/perf/benchmark_record.py:106-115`, `tools/calibrate_simq.py:230`.

**Change:**
- Pipeline: remove the import, `run_phase("memory_update", ...)`, its `costs` line and `t_start`. **Keep** `_memory_trigger_events` and its `WorldEventCategory` import: the habit block uses the list until step 8.
- Scorer: remove block 4c (:295-312), the `memory_adjustment` term (:392), the keyword (:448), the docstring term (:74) and the field on the route schema. The term is 0.0 today, so every score stays the same.
- Cognition: remove `TemporalModel` and its four entry classes with `SubjectiveModel.time`; `CausalMemory`, `CausalMemoryEntry` with `MemoryModel.causal`; `SpatialMemory.visited_regions` and `known_resource_sites` with `RegionVisitMemory`, `ResourceSiteMemory`; the canonical keys `time`, `causal`, `visited_regions_count`.
- Scheme: `"flat-sha256-v6"`, one comment line in the style of :20-29, `HashScheme.FLAT_SHA256_V6` and its docstring clause. Steps 3 to 5 change only the fixture digest; for step 6 see "Hash scheme and pull requests".
- Comments that name the phase: `known_places.py:7,15`, `cognition_write.py:16-18`, `pipeline_phases/movement.py:287`, `pipeline_phases/actions.py:90,354`, `combat_engagement/phase.py:98-134,423`, `domains/world_emergence/schema.py:61`. Say "an earlier phase". Change no code there.
- Rule 9: `temporal_pressure`, `causal_spatial_memory`.
- Declare the removed names.

**Do NOT touch:** the `COMBAT_LOSS` events; the `known_places` phase; `SpatialMemory`'s three live maps.

**Verify:** test_plan section 1, rows of step 2; `test_proof_digest_contract.py`.

### Step 3 — Role model (F15, P26)
**Files:** delete `src/strategy/role_model_phase.py`, `role_model_imitation.py`. Edit `pipeline.py`, `feature_flags.py`, `access_audit/*`, `src/core/cognition.py`, comments in `cognition_write.py`, `lifecycle.py:135`, `combat_engagement/phase.py:287-311`.

**Change:** remove the pipeline block, the flag, `RoleModelBundle`, `CognitionModel.role_model`, the canonical key and the section heading. Declare both. Remove the two `role_model_phase.py` entries in `tests/unit/engine/test_decisions_read_bodies_through_perception.py:28,60`, `codebase/structure/importlinter.toml:172-173` and `import_layers_baseline.txt:116-117`. Rule 9: `role_model_imitation`.

**Do NOT touch:** `cognition_capacity.py`; the species `intelligence_tier` data (its corpus check stays).

**Verify:** rows of step 3; `lint-imports --no-cache --config codebase/structure/importlinter.toml`.

### Step 4 — Fields nothing reads (P14, P15, P16, P18, P20, P22, P24, the cognition betrayal list)
**Files:** `src/core/cognition.py`, the rule 9 files.

**Change:** remove `AmbitionProfile`, `MoralPreferenceProfile`, `RiskModel`, `ExperienceMemory`, `SocialMemory`, `RouteMemory`, `FailedSearchMemory`, `TrustEntry`, `PartnerMemory`; the fields `ambition`, `moral`, `risk`, `experience`, `social`, `safe_routes`, `dangerous_routes`, `failed_search_locations`, `home_base`, `private_trust`, `known_partners`, `betrayal_records`; and their canonical keys. Fix the class docstrings that list them. Rule 9: `declared_cognition_schema`. Declare all.

**Do NOT touch:** `RoleFitPreference`, `NamedIntentionBundle`, `RelationshipModel.public_reputation`, `CombatMemory`, `HabitMemory` (step 8).

**Verify:** rows of step 4.

### Step 5 — Perception model (P27)
**Files:** delete `src/domains/perception/`. Edit `src/core/cognition.py`, `src/domains/fame/legend.py:34,76-94`, `tools/mechanism_registry/mechanism_registry_completeness_check.py:175`, `docs/engine/capability_registry.yaml:76-81`.

**Change:** remove `PerceptionModel`, `PerceivedEntity`, `PerceivedResource`, `PerceivedService`, `PerceivedThreat`, `PerceivedOpportunity`, `IgnoredSignal`, `SubjectiveModel.perception` and its key; `LegendFactService.to_world_signal` with the imports only it used. Rule 9: `perception`; delete the capability entry too, as it describes the deleted model as OFFICIAL. Declare all.

**Do NOT touch:** the attribute `perception` (`data/content/foundation/attributes.yaml`); `src/domains/combat_engagement/perception.py`, `src/engine/perception*`, the sense profiles.

**Verify:** rows of step 5. `SubjectiveModel` is left with `knowledge` and `emotion`.

**Found in the build:** the completeness check's pinned counts also fall with the deleted code (`total_targets` 61 to 60, `bound` 58 to 57, wider `candidates` 67 to 66, `wired` 19 to 18, exclusions 18 to 17). The plan had not named them.

### Step 6 — Stored guesses, search zones, marriage tick, last outcome, detour depth (item 6, P28, P29, P30), after the trust ticket is merged
**Files:** the run 3 list, strategic half: `strategic.py`, `canonical_strata.py`, `builder.py`, `update_models/strategic.py`, `patches.py`, `capacity_enforcement.py`, `core_actions.py`, `strategic_systems/*`, `social_systems/appraisal.py`, `information/trust.py`, `cognition_capacity.py`, observability.

**Change:**
- Remove `HypothesisState`, `CandidateZone` and `StrategicComponent.hypotheses`, `candidate_zones`; `CognitionProfile.max_hypotheses`, `max_candidate_zones`, `reserved_detour_depth`; `MarriageState.married_tick`; `SourceTrustEntry.last_outcome`.
- `update_models/strategic.py`: the four list fields, their lines in the no-op test (:97-99) and in the merge (:142-145), the type imports, the words in the docstring at :90.
- `patches.py:581-582,610-611`; `builder.py` parameters and entries (:454-470, :497-519) and imports; `cognition_capacity.py:38,51-52,55`.
- `capacity_enforcement.py`: sections 5 and 6, the two names in both `any_removals` tests and the two `replace` arguments; renumber section 7.
- `detour.py`: the hypothesis block, its log, its part in the early return and in the update. `belief.py`: the loop at :225-230 and the argument at :242.
- `cognition_export.py:23,116-128`, and the comments at `intelligence.py:512-515`.
- Writers: `core_actions.py:547`, `appraisal.py:476`, `trust.py:58`. Drop a parameter or local that is then unused.
- Observability: `hypothesis_delta_count`, `hypothesis_change_count`, their branches, and the Hypotheses section of the run report (Q3).
- `canonical_strata.py:57-58` and `canonical_reference.py:51-52`. `married_tick` and `last_outcome` leave through `asdict`.
- Declare all.

**Do NOT touch:** `interactions`, the trust arithmetic, `max_leads`, `max_concerns`, `max_active_projects`, `max_committed_intentions`; the trim order of leads, concerns and projects; the root-cause "hypothesis" of `src/observability/understanding/` (another meaning).

**Verify:** rows of step 6.

### Step 7 — Social shells (item 6), after the trust ticket is merged
**Files:** the run 3 list, social half: `models/social.py`, `canonical_strata.py`, `builder.py`, `state.py`, `update_models/social.py`, `social_systems/{relationships,memory}.py`; the rule 9 files.

**Change:**
- `models/social.py`: remove `BetrayalRecord`, `debt_history`, `fear_history`, `salience_history`, `place_attachment`, `betrayal_records`.
- `update_models/social.py`: remove `debt_delta`, `fear_delta`, `salience_delta`, `place_attachment_delta`, `betrayal_records_add`, with their terms in `is_noop` and in the merge.
- `relationships.py`: the copies, loops and `replace` arguments in `process_update`; delete `prune_low_salience`, and its row in the trust ticket's guard test if that lists it as an allowed reader (its test plan, line 53).
- `social_systems/memory.py`: delete `tick_place_attachment` and the imports only it used; keep `check_nemesis_promotion`.
- `builder.py:28,543-572`; the import in `state.py:25`; `canonical_strata.py:76,77,80,83,86` and the same keys in `canonical_reference.py`.
- The comment at `tests/architecture/test_social_write_paths.py:36`.
- Rule 9: `commitment_betrayal`.
- Declare all.

**Do NOT touch:** `betrayal_count`, `betrayal_increment`, trust, familiarity, grudge, bonds, nemesis, `regional_reputation`, `combat_loss_counts`.

**Verify:** rows of step 7.

### Step 8 — Habit bias (F13), after the trust, tie rule and skills tickets are merged
**Files:** delete `src/domains/emotion/habit_phase.py`, `habit_service.py`. Edit `emotion/__init__.py:9,15`, `pipeline.py`, `feature_flags.py`, `access_audit/*`, `src/core/cognition.py`, `src/engine/tactical.py:404-424`, `src/engine/movement.py:61-77,598`, `src/engine/decision/decide.py:67,316`.

**Change:**
- Merge main first. Search again for `HABIT`, `live_action_style` and `memory.habit`, as those tickets move this code.
- `tactical.py`: keep `style = entity.combat.action_style`; remove the comment, the `flags` local and the branch.
- Delete `live_action_style`; both callers read `entity.combat.action_style`.
- Pipeline: remove the habit block and `_memory_trigger_events`, `_recent_events_for_memory` and the `WorldEventCategory` import if nothing else there uses them. Shorten the comment above `known_places`.
- Remove `HabitMemory`, `MemoryModel.habit` and its key. Declare both.
- Re-record the live-signal golden (rule 7).

**Do NOT touch:** the other emotion services; `get_action_style_for_bravery`; `is_evasive_flight`.

**Verify:** rows of step 8.

**Found in the build:** `test_emotion_recovery_habit_scenarios.py` holds no test of the habit bias (the test at :17 is about frustration), so all three tests stay and only the two unused habit imports go.

### Step 9 — Docs, registry rows, equality proof
**Files:** docs of the section below; `registries/mechanisms.yaml`; `equality_arm.py` in this folder.

**Change:** see "Docs" and "Equality proof". Registry: what is left of point 5 of "Decided" (text corrections).

**Verify:** test_plan section 5, then the proof result copied into the ticket.

## Equality proof

Hash code: `CanonicalStateHasher.to_canonical_data` (`src/engine/checkpoint.py:311`), serialised as `get_hash` does (sorted keys, compact JSON, sha256). One script, run once in a frozen copy of the base commit and once in a frozen copy of the head. In the base copy it takes the removed keys out before hashing and counts any value that is not the default. Each arm uses `tools.test_architecture.rpg_gate_run.build_kernel` (real kernel, default flags, pinned governor).

```python
"""One arm of the equality proof. cwd = the frozen tree. python3 -B equality_arm.py <old|new> <world> <seed> <ticks> <out.json> --part A [B] [--save <moment>] [--from <moment>]"""
import argparse, collections, hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0, os.getcwd())
p = argparse.ArgumentParser()
p.add_argument("side", choices=["old", "new"]); p.add_argument("world"); p.add_argument("seed", type=int); p.add_argument("ticks", type=int); p.add_argument("out")
p.add_argument("--part", nargs="+", choices=["A", "B"], required=True); p.add_argument("--save"); p.add_argument("--from", dest="start")
a = p.parse_args()
from src.engine.checkpoint import CanonicalStateHasher
from tools.rpg_measure.goal_baseline_common import kernel_for_state, load_moment, save_moment
from tools.test_architecture.rpg_gate_run import build_kernel

A = {("cognition", "subjective"): ("perception", "risk", "time"), ("cognition", "memory"): ("experience", "causal", "social"),
     ("cognition", "memory", "spatial"): ("visited_regions_count", "home_base"), ("cognition", "motivation"): ("ambition", "moral"),
     ("cognition", "relationships"): ("private_trust_count", "betrayal_records_count"), ("cognition",): ("role_model",)}
B = {("cognition", "memory"): ("habit",), ("strategic",): ("candidate_zones", "hypotheses"),
     ("social",): ("debt_history", "fear_history", "salience_history", "place_attachment", "betrayal_records")}
GONE = [row for part in a.part for row in {"A": A, "B": B}[part].items()]
seen = collections.defaultdict(collections.Counter)   # removed key -> its values, to show what was thrown away

def projected(state):
    data = json.loads(json.dumps(CanonicalStateHasher.to_canonical_data(state)))   # a copy: never edit the entities' cached dicts
    if a.side == "old":
        for body in data["entities"].values():
            for path, names in GONE:
                at = body
                for step in path: at = at[step]
                for name in names: seen[".".join((*path, name))][json.dumps(at.pop(name), sort_keys=True)] += 1   # KeyError = the list is wrong
            if "B" not in a.part: continue
            for m in body["strategic"]["marriages"].values(): seen["married_tick"][str(m.pop("married_tick"))] += 1
            for t in body["strategic"]["source_trust"].values(): seen["last_outcome"][str(t.pop("last_outcome"))] += 1
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

run_id = f"cut_{a.side}_{a.world}_{a.seed}"
kernel = kernel_for_state(load_moment(Path(a.start))[0], run_id) if a.start else build_kernel(a.world, a.seed, run_id)
digests = {kernel.state.tick: projected(kernel.state)}
for n in range(1, a.ticks + 1):
    kernel.tick_once()
    if n % 50 == 0 or n == a.ticks: digests[kernel.state.tick] = projected(kernel.state)
    if a.save and n == a.ticks // 2: save_moment(kernel.state, a.world, Path(a.save))
kernel.shutdown()
json.dump({"digests": digests, "removed_values": seen}, open(a.out, "w"), indent=1, sort_keys=True)
```

Which trees: for one pull request, base = the commit before step 1, head = the last commit, `--part A B`. For two, each part has its own proof: Part A from the commit before step 1 to the end of step 5 with `--part A`; Part B from the main it branches from, with Part A and the trust ticket in, to its last commit with `--part B`. Part B also loads Part A's `moment.bin` in its head and runs one tick: a checkpoint from before both parts still loads.

Runs for each proof, for `frontier_living_world` s42 and `crowded_frontier` s42, 2000 ticks:
1. `old ... --save moment.bin` and `new ...`: the `digests` maps must be equal.
2. `old ... --from moment.bin` and `new ... --from moment.bin`, 1000 ticks each: equal again. This is the old checkpoint loading in the new build and going on the same way.

If step 1 differs, find the first unequal tick and compare the two JSON documents there. In `removed_values`, only `married_tick` and `last_outcome` (Part B) may hold more than one value, and `imitation_fidelity` is a constant 0.5. Report how many marriages and trust entries appeared. If a world has none, that field is not exercised: say so.

Remove the script's run directories by run id afterwards. The runs need a host slot, which the planner asks for. The implementer writes the script and runs nothing.

## Docs (step 9)

- `docs/guides/feature_flags.md:59,61,63` (done with each flag).
- `docs/mechanics/04_strategic_cognition.md`: role model :376-394, habit :577-594, memory update :866-890, perception (section 5), `married_tick` :1075,1088, lists at :1526,1874, the scoring formula's memory term. `05_world_evolution.md:562,819`. `07_social_political_dynamics.md:98-102,136-137,150-151`.
- `docs/engine/authoritative_pipeline.md:32`; `docs/engine/capability_registry.yaml` (done in step 5); scheme name in `deterministic_execution.md:87,107,117`, `known_limitations.md:178`, `contracts/substrate_baseline_contract.md:68`, `docs/performance/benchmark_identity_schema.md:449`; a v6 row (and a v7 row if there are two parts) in `docs/performance/baseline_invalidation_ledger.md`; a note in `docs/architecture/performance_optimization_decisions.md:585-592`.
- `docs/core/entities.md:60`, `update_intents.md:50`; `docs/architecture/cognition_domain_ownership.md:14,21`.
- `docs/simulation/belief_and_detour_contract.md:94,117,146`, `intelligence_system_contract.md:86,95`, `social_systems_contract.md:102-105,140`. In `docs/simulation/domains/`: delete `memory_contract.md`, `perception_contract.md` and `time_contract.md` if nothing live is left in them; edit `emotion_`, `social_memory_`, `adventure_contract.md` and `domain_ownership_map.md`.
- `docs/cognition/capability_and_knowledge_contract.md` (`memory_adjustment`), `docs/world/culture_drift_contract.md:198`, `fame_legend_contract.md:148`, `opportunity_providers_contract.md`.
- `docs/guidelines/intentional_divergences.md`: one new entry (class Unified, test path = the v5 form test); amend 2.160 (declared removals load); note 2.47.
- `docs/plans/systemic_world/cognition_milestone_design.md:734,753,895` (ambition is cut), `memory_foundation_design.md` (step 1 done), `docs/world_rules/knowledge-agency/perception.md`, `docs/world_rules/capability-progression/learning-adaptation.md`, `docs/plans/unreachable_mechanism_classification.md`.
- Leave archive, audits and brainstorm pages.
- **Parity rows, listed for the milestone and not edited:** COMB-312, 354; INFRA-223, 395, 429; PROG-053, 054, 055; SOC-050, 231, 248, 252, 263, 270, 276; STRAT-001, 012, 105, 227, 261, 262, 264, 268, 270; SUB-381; WORLD-122. Rows whose `test_path` names a deleted file: `infrastructure.yaml:11796`, `strategic_cognition.yaml:2692-2693,4001,4033-4037,4075`, `substrate.yaml:5245`.

## Scope Guards

- Nothing in investigation section 4 is cut.
- No change to `src/core/skills.py`, `src/engine/{tactical_hold,legality,hostility,side_defence,appraisal,danger_reports}.py`, `src/engine/domain/skill_actions.py`, `src/engine/decision/strike_candidates.py`, `src/progression/leveling.py`. The `appraisal.py` in step 6 is `src/systems/social_systems/appraisal.py`.
- No new flag, no replacement record, no alias for an old name, no re-export.
- The other cut ticket's items stay (F3, F6, F10 to F12, F14, F17, P1 to P13, P25, P33 to P37).
- No gate loosened, no baseline raised, no perf baseline file edited.

## Dependency Map

Steps 1 to 9 run in order. Step 1 comes first because every cut declares names in its tables. Step 2 sets the scheme and `_v5_form` for steps 3 to 5. Steps 6 to 8 wait for the trust ticket; step 8 also for the tie rule and skills tickets. Step 9 is last (Part A does its own share if it lands alone).

## Acceptance Criteria Map

| Criterion | Steps | Verified by |
|---|---|---|
| A name search finds no reader, writer, profile key, world setting or test left | 2 to 8 | test_plan section 5, name search. Allowed hits: the declared-removal tables, `_v5_form`, divergence and archive pages, the parity rows until the milestone, history notes in `mechanism_state_caller_check.py` |
| The PR names each cut that moves the hash; equal hashes after projection | 2 to 9 | `_v5_form` test on every commit; the equality proof |
| An old checkpoint still loads | 1, and "declare" in 2 to 8 | the new checkpoint tests; proof run 2 |
| Mechanisms rows removed or corrected; parity rows listed | 2 to 5, 7 (rule 9), 9 for text | `test_mechanism_state_caller_check.py`, `test_mechanism_atlas_regenerate.py`, `test_mechanism_capabilities_regenerate.py`, `test_mechanism_wiring_map_classdef.py`; the parity list above |

## Decided (rpg-planner, 2026-12-29)

**One pull request, scheme v6 throughout**, as the owner approved. Runs 1 and 2 are built on the branch and wait there for the trust ticket; the "Part A / Part B" shape is not used unless the owner allows a second move.

All six recommendations below are accepted. Registry rows go in the same commit as their symbol, not in step 9. Both pin updates (digest fixture, live-signal golden) are confirmed, within rule 7.

1. **Whole time model or only `delay_risks` (run 1)?** Recommended and planned: whole. Its one writer is F5's phase.
2. **P30 here or in the sister ticket (run 3)?** Recommended and planned: here. It does not move the hash, but it changes the saved field list, and the reader for that lands here.
3. **The `hypothesis` columns and report section in observability (run 3)?** Recommended and planned: cut; they are always 0. Two files' columns change for anyone who reads old and new run artifacts together.
4. **The pinned digest fixture and the live-signal golden change (run 1).** The owner allowed one hash move (#1093 8026826158). The planner confirms both pin updates. A second move is in "Hash scheme and pull requests".
5. **`registries/mechanisms.yaml` (each row with its symbol, rule 9).** Remove `perception`, `temporal_pressure`, `causal_spatial_memory`, `role_model_imitation`, `declared_cognition_schema` (bound to `RiskModel`), `commitment_betrayal` (bound to `BetrayalRecord`) and any `depends_on` that names them; correct the text of `social_memory`, `affection_relationship_bonds`, `known_places`, `sense_gated_detection`, `commitment_pressure_consequences`. The text corrections are step 9.
6. **`COMBAT_LOSS` events lose their last readers.** Recommended: keep here (they are hashed content) and file a ticket.

## Anti-Drift Notes

- "Reads only empty" code is deleted, not guarded.
- Do not delete a test that uses a dead field as a marker for a live rule: test_plan section 2.
- `SubjectiveModel`, `MemoryModel`, `SpatialMemory`, `MotivationModel` and `RelationshipModel` stay, smaller.
- Fields that stay keep their order. Append nothing.
