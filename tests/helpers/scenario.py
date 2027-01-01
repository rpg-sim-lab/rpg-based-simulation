"""Shared scenario helper: compile -> stage -> run -> observe, with an optional control arm.

Level contract: docs/testing/test_taxonomy.md section 5; the rules a scenario file follows are in
tests/mechanic_scenarios/README.md. `run_scenario` runs one scene; `run_with_control` runs it twice, differing
in one thing only (the staging, or one rule switched off), and checks the staged scene of both arms first.

By default a run does not depend on the host's speed: the governor is pinned (`PinnedNormalGovernor`) and the
executor is the sequential one.

The helper owns no gameplay knowledge: it neither knows a mechanic nor mutates state outside the kernel's
own tick. Staging callables receive a state and return a NEW staged state (`dataclasses.replace`); they never mutate
the state they are given, because authoritative state is immutable (docs/core/state.md).
"""

from __future__ import annotations

import os
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Any, Callable, ContextManager, Dict, Literal, Optional, Tuple

from src.config.profiles import PROD_SMALL, RuntimeProfile
from src.core.state import AuthoritativeState
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import IWorkExecutor, LocalSequentialExecutor
from src.engine.governor import ResourceGovernor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

DEFAULT_SEED = 42
DEFAULT_WORLDS_DIR = os.path.join("data", "worlds")
DEFAULT_FLAGS: Dict[str, Any] = {"no_frame_pacing": True}

Stage = Callable[[AuthoritativeState], AuthoritativeState]
Observe = Callable[[AuthoritativeState], Any]
Until = Callable[[AuthoritativeState], bool]
Arm = Literal["treatment", "control"]
SetupCheck = Callable[[AuthoritativeState, Arm], bool]
RuleOff = Callable[[], ContextManager[object]]
GovernorFactory = Callable[[], ResourceGovernor]
ExecutorFactory = Callable[[], IWorkExecutor]


@dataclass(frozen=True)
class ScenarioRun:
    """One executed scenario: what was staged, what the kernel produced, what was observed.

    `ticks` is the number of ticks actually run (fewer than asked when `until` matched). `trace` holds one
    entry per tick run when a `trace` observer was given. `first_tick` is the state tick at which `until`
    first held, else None."""

    seed: int
    ticks: int
    observed: Any
    final_state: AuthoritativeState
    final_hash: str
    initial_state: Optional[AuthoritativeState] = None
    trace: Tuple[Any, ...] = ()
    first_tick: Optional[int] = None


@dataclass(frozen=True)
class ControlledRun:
    """Treatment and control arms of one scenario, run with the same seed, profile and ticks."""

    treatment: ScenarioRun
    control: ScenarioRun


def compile_world(world_id: str, seed: int = DEFAULT_SEED, worlds_dir: str = DEFAULT_WORLDS_DIR) -> AuthoritativeState:
    """Compile a declared world into a fresh authoritative state (one world per test)."""
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository

    spec, context = WorldRepository(worlds_dir).load_world_with_context(world_id)
    state, _report = WorldCompiler.compile(spec, seed, context=context)
    return state


def empty_inventories(state: AuthoritativeState) -> AuthoritativeState:
    """The state with every entity's inventory emptied. Declared inventory profiles are applied at compile (EXCH-02), so a scenario about
    movement or combat judgement that must not depend on what a body carries (a leader's hoard changes its judgement) stages this explicitly."""
    from dataclasses import replace

    from src.core.state import InventoryComponent
    return replace(state, entities={i: replace(e, inventory=InventoryComponent()) for i, e in state.entities.items()})


def scenario_kernel(
    state: AuthoritativeState,
    *,
    seed: int = DEFAULT_SEED,
    profile: RuntimeProfile = PROD_SMALL,
    flags: Optional[Dict[str, Any]] = None,
    governor: Optional[GovernorFactory] = PinnedNormalGovernor,
    executor: Optional[ExecutorFactory] = LocalSequentialExecutor,
) -> Kernel:
    """The kernel `run_scenario` runs, for a scene that changes something between two ticks and so steps it itself. The caller shuts it down.

    `governor` and `executor` are as in `run_scenario`."""
    return Kernel(profile=profile, state=state, rng=DeterministicRNG(seed),
                  flags=dict(DEFAULT_FLAGS if flags is None else flags),
                  governor=None if governor is None else governor(),
                  executor=None if executor is None else executor())


def run_scenario(
    state: AuthoritativeState,
    *,
    ticks: int,
    observe: Observe,
    stage: Optional[Stage] = None,
    seed: int = DEFAULT_SEED,
    profile: RuntimeProfile = PROD_SMALL,
    flags: Optional[Dict[str, Any]] = None,
    trace: Optional[Observe] = None,
    until: Optional[Until] = None,
    governor: Optional[GovernorFactory] = PinnedNormalGovernor,
    executor: Optional[ExecutorFactory] = LocalSequentialExecutor,
) -> ScenarioRun:
    """Stage `state`, advance the real kernel `ticks` ticks, then observe the final authoritative state.

    `trace` is called on the state after every tick. `until` is checked after every tick and stops the run
    at the first tick where it holds.

    `governor` and `executor` are zero-argument factories, called once per run, so two runs share no object.
    Leaving them out gives the pinned governor and the sequential executor; None means the kernel's own choice."""
    if ticks < 0:
        raise ValueError("ticks must be >= 0")
    staged = stage(state) if stage is not None else state
    kernel = scenario_kernel(staged, seed=seed, profile=profile, flags=flags, governor=governor, executor=executor)
    entries = []
    ran = 0
    first_tick = None
    try:
        for _ in range(ticks):
            kernel.tick_once()
            ran += 1
            if trace is not None:
                entries.append(trace(kernel._state))
            if until is not None and until(kernel._state):
                first_tick = kernel._state.tick
                break
        final_state = kernel._state
        return ScenarioRun(seed=seed, ticks=ran, observed=observe(final_state), final_state=final_state,
                           final_hash=CanonicalStateHasher.get_hash(final_state), initial_state=staged,
                           trace=tuple(entries), first_tick=first_tick)
    finally:
        kernel.shutdown()


def run_with_control(
    build_state: Callable[[], AuthoritativeState],
    *,
    ticks: int,
    observe: Observe,
    stage_treatment: Stage,
    check_setup: SetupCheck,
    stage_control: Optional[Stage] = None,
    control_rule_off: Optional[RuleOff] = None,
    seed: int = DEFAULT_SEED,
    profile: RuntimeProfile = PROD_SMALL,
    flags: Optional[Dict[str, Any]] = None,
    trace: Optional[Observe] = None,
    until: Optional[Until] = None,
    governor: Optional[GovernorFactory] = PinnedNormalGovernor,
    executor: Optional[ExecutorFactory] = LocalSequentialExecutor,
) -> ControlledRun:
    """Run the scenario twice from fresh states: once as the treatment, once as the control.

    `build_state` is called per arm, so the arms share nothing. The control differs in one of two ways: its
    staging (`stage_control`; None leaves it unstaged), or `control_rule_off`, a factory of a context manager
    that switches one rule off. With the latter the control is staged by `stage_treatment` and its kernel is
    built, ticked, observed and shut down inside the context. Giving both raises ValueError.

    `check_setup(state, arm)` reads each arm's staged state, `arm` being "treatment" or "control". Both arms
    are checked before either runs, and anything but True fails.

    `governor` and `executor` are passed to `run_scenario`."""
    if stage_control is not None and control_rule_off is not None:
        raise ValueError("give stage_control or control_rule_off, not both: the arms may differ in one thing only")

    def staged(staging: Optional[Stage], arm: Arm) -> AuthoritativeState:
        state = build_state()
        if staging is not None:
            state = staging(state)
        _require_setup(check_setup, state, arm)
        return state

    treatment_state = staged(stage_treatment, "treatment")
    control_state = staged(stage_treatment if control_rule_off is not None else stage_control, "control")

    def run(state: AuthoritativeState) -> ScenarioRun:
        return run_scenario(state, ticks=ticks, observe=observe, seed=seed, profile=profile, flags=flags,
                            trace=trace, until=until, governor=governor, executor=executor)

    treatment = run(treatment_state)
    with nullcontext() if control_rule_off is None else control_rule_off():
        control = run(control_state)
    return ControlledRun(treatment=treatment, control=control)


def _require_setup(check_setup: SetupCheck, state: AuthoritativeState, arm: Arm) -> None:
    try:
        holds = check_setup(state, arm)
    except AssertionError as exc:
        raise AssertionError(f"setup check failed in the {arm} arm: {exc}") from exc
    if holds is not True:
        raise AssertionError(f"setup check failed in the {arm} arm: it returned {holds!r}, not True")


def body_events(state: AuthoritativeState, body_id: int, category: WorldEventCategory) -> Tuple[WorldEvent, ...]:
    """The events of `category` whose subject is `body_id` that `state` still holds.

    `recent_world_events` is a rolling window of 500: older events are gone, so a long scene should trace
    per tick (comparing `event.tick`) rather than read the final state."""
    return tuple(e for e in state.recent_world_events if e.category == category and e.subject == str(body_id))


def occurs_within(run: ScenarioRun, pred: Callable[[Any], bool], ticks: int) -> bool:
    """Whether `pred` holds for any of the first `ticks` trace entries of `run`.

    Raises when the answer would be empty of meaning: no trace, or a trace shorter than `ticks` with no
    match in it."""
    if not run.trace:
        raise ValueError("occurs_within needs a run made with trace=")
    if any(pred(entry) for entry in run.trace[:ticks]):
        return True
    if len(run.trace) < ticks:
        raise ValueError(f"asked about {ticks} ticks, the run traced {len(run.trace)}")
    return False


def delta(run: ScenarioRun, read: Callable[[AuthoritativeState], Any]) -> Any:
    """`read` at the last tick run minus `read` on the staged state before tick 0."""
    if run.initial_state is None:
        raise ValueError("delta needs a run made by run_scenario")
    return read(run.final_state) - read(run.initial_state)
