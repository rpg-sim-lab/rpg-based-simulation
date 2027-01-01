---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK
artifact_type: plan
date: 2027-01-01
tags: [observability]
---

# Plan

## Goal
The engine no longer imports or names SimQ. Whoever builds a kernel passes the observers the run shall have. Same state hash, same scores.

## Design
An observer receives each finished event envelope of a run and is closed once at the end. Events are extracted after authoritative apply, so this is the post-apply hook of decision 80 (B). The engine owns the interface; SimQ implements it.

Rejected:
- A process-wide registry that SimQ enters at import or start-up: hidden global state, leaks between tests, and a run's observers would depend on what was imported.
- Calling SimQ on the tick thread with (prior, current, update): changes what SimQ reads (D80C's subject) and costs tick time.

### Seams (called from outside their module)
New module `src/engine/run_observer.py`:
```python
@dataclass(frozen=True)
class RunObserverContext:
    run_id: str
    run_dir: Optional[str]

class RunObserver(Protocol):
    def on_envelope(self, envelope: Any) -> None: ...   # recorder's drain thread
    def close(self) -> None: ...                        # once, after EventRecorder.shutdown() returned

RunObserverFactory = Callable[[RunObserverContext], Optional[RunObserver]]

def build_run_observers(factories: Sequence[RunObserverFactory], context: RunObserverContext) -> tuple[RunObserver, ...]
def close_run_observers(observers: Sequence[RunObserver]) -> None
```
Changed or added elsewhere:
- `Kernel.__init__(..., run_observers: Sequence[RunObserverFactory] = ())`; read-only property `Kernel.run_observers -> tuple[RunObserver, ...]`. `Kernel.quality_hub` is removed.
- `EventRecorder(..., envelope_fns: Sequence[Callable[[ObservabilityEventEnvelope], None]] = ())`, and the same on `QueueDrainWorker`, replacing `quality_fn`.
- `src/simulation_quality/wiring.py`: `build_simq_observer(context) -> Optional[SimQRunObserver]` and `quality_hub_of(observers) -> Optional[QualityHub]`, replacing `build_quality_wiring`.
- `src/observability/standard_run_observers.py`: `STANDARD_RUN_OBSERVERS = (build_simq_observer,)`, the one place that says what a normal run has. It must not import `src.engine` (contract c02), so it is a constant with an inferred type.
- `ScenarioRuntimeService(..., run_observers=())` and `ScenarioCheckpointer.restore(path, spec, run_observers=())` hand it to their kernel.

`envelope` is typed `Any` in the engine module on purpose: importing the envelope type would add a new engine-to-observability line to the import baseline.

### Key and lifecycle
No durable state, no state or checkpoint field, no event. An observer belongs to one kernel and is identified by the `run_id` in its context. It is created in `Kernel.__init__`, before the recorder, only when observability is not OFF. It is closed once in `Kernel.shutdown`, after the recorder has shut down. The kernel holds the tuple; nothing else clears it.

`close` is not a promise that no envelope follows. The recorder waits at most 1 second for its drain thread, so a slow batch can still deliver afterwards. This is so today; `QualityPersistence.write` answers a late write with a warning. An observer must accept a late `on_envelope` without raising, and the docstring says so. Changing the wait is not part of this ticket.

### Who else can use it
- The watching-the-world epic: a chronicle writer that turns the envelopes of a run into a file.
- A counter of envelopes per type, which D80C wants as an output (D80C itself reads the file offline and may not need the hook).
Neither is built or promised; both only need envelopes and a close. An observer that needs the state or the recorder's pressure mode does not fit; that is the limit of this hook.

### Errors
- An exception in one `on_envelope` counts in `failure_count`, as today, and does not stop the other observers. In the recorder's last drain it is logged and not counted, as today; there too the other observers still get the envelope.
- An exception in `close` is logged as a warning and the next observer is still closed.
- A factory that raises stops the kernel's construction, as an unknown `QUALITY_FEED_MODE` does today. `build_run_observers` first closes what it has built.
- A SimQ hub that cannot be built is still only a warning; the factory returns None.

## Steps (each one commit, tests green)
1. **Recorder takes several envelope functions.** `queue.py`, `event_recorder.py` (constructor, last drain), the kernel's one call, and the tests that name `quality_fn`. Do not rename `test_event_recorder_quality_fn.py`: the parity ledger cites it. Order per envelope stays file, stream, observers.
2. **The hook, and SimQ behind it.** New module; kernel block, property and the two shutdown blocks, and `__slots__` of `Kernel` and `ScenarioRuntimeService`; `wiring.py` (the factory still calls `build_feed_from_env()`, which raises on an unknown mode and returns None when scoring is disabled); the standard constant; every site in the table; the API. Tests that read the hub through the kernel pass the observers and use `quality_hub_of(kernel.run_observers)`. `SimQRunObserver.close` does what the kernel does today: report, then persistence shutdown.
3. **Lock it.** Remove the line from `import_layers_baseline.txt`, regenerate the layers block with `python3 -m codebase.structure.import_contracts`, and add a hand-written forbidden contract `c16_engine_not_simulation_quality` (source `src.engine`, forbidden `src.simulation_quality`, `allow_indirect_imports = true` like its neighbours). Add the construction-site test.
4. **Docs.** `docs/engine/kernel.md` (shutdown order), `docs/simulation_quality/quality_scoring_contract.md` (who wires the hub), and other active docs or skills that say the kernel builds the hub. Also `docs/performance/simq_isolation_overhead.md` and `docs/guides/simulation_quality.md`. `kernel.md` and the comment in `EventRecorder.shutdown` promise more than the 1-second wait gives; correct them. Regenerate the perf inventories with their tools if `--check` fails (the wall-clock one names `build_quality_wiring`). The parity ledger waits for the milestone.

## Construction sites
| Site | After |
|---|---|
| `src/api/engine_manager.py` | standard; `src/api/server.py` takes the hub with `quality_hub_of(kernel.run_observers)` |
| `src/api/routes/scenarios.py` (restore), through `scenario_checkpoint.py` and `scenario_runtime.py` | standard, passed through |
| `src/cli/entry.py`, `src/lab/orchestrator.py` (2), `src/observability/{sweeper,mining/controller,readiness/harness}.py` | standard |
| `src/certification/harness.py` (3), `src/perf/{bench_harness (2),long_run_harness (3),profile_governance}.py` | standard, so the numbers stay comparable |
| `tools/perf/{_profiling_common,profile_engine,profile_sweep (2)}.py`, `tools/execution_census.py` | standard, same reason |
| `tools/{calibrate_simq (kernel),entity_lifecycle_score,balance_measure,personality_audit}.py`, `tools/release/generate_release_proof.py` | standard |
| `tools/test_architecture/rpg_gate_run.py` | NOT edited: `harness_hash` covers it, an edit makes every gate baseline stale; nothing reads its scores |
| `tools/rpg_measure/goal_baseline_common.py` | none: it copies the gate's kernel; nothing reads its scores |
| `src/domains/campaigns/orchestrator.py` | none: its one caller, `calibrate_simq.py`, scores the event file itself; a domain module should not carry observers |
| `src/domains/campaigns/runner.py` | none: only tests call it |

The last four score today and will not afterwards. Their runs lose `quality_scores.jsonl` and `quality_report.json`, which nothing reads. The site test lists them by name, each with its reason, so that a later reader sees that they stopped on purpose (rpg-planner agreed to the four, 2027-01-01).

The PR body says in one sentence: the gate kernel and the goal baseline run without scoring from this merge on, so their run times, memory and counts of shed or dropped events before and after it are not comparable.

Five `Kernel(...)` calls in `experiments/spatial_rendering/prototype/` also stop scoring. They are prototypes outside `src/` and `tools/`; the site test does not cover them.

## Limits for the implementer
- Do not touch: scorers, `quality_hub.py`, `config/simulation_quality/*`, `rpg_gate_run.py`, `rpg_gate_harness.py`, `tests/helpers/kernel_pinning.py`, any tick phase.
- Code-health ceilings have no slack: `ScenarioSweeper.run_sweep` (289), `MiningExperimentController.execute_experiment` (153), `ScenarioLabOrchestrator.run_lab` (379), `create_v2_app` (85). Where one more line would break a ceiling, move the kernel construction into a small helper (in `run_lab` the two calls become one). Do not join lines to pass and do not raise a ceiling.
- Also without slack: `Kernel.__init__`, `Kernel.shutdown` and `kernel.py` (they should shrink), `QueueDrainWorker._run` (complexity 32), BLE001 in `queue.py` and `event_recorder.py` (5 each). The new module has no allowance at all.
- New imports go to the top of the module (PLC0415 has no slack). If that makes an import cycle, stop and ask.
- No ticket id or phase name in identifiers.
- Any other need to widen the scope: ask codebase-planner.

## Revert
Revert the PR. No data, checkpoint or config format changes.
