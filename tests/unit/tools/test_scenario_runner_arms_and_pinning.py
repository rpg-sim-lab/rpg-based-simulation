"""The shared scenario runner (tests/helpers/scenario.py): host independence, the two ways a control arm differs and the setup check."""
from __future__ import annotations

import itertools
import time
from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import AuthoritativeState
from src.engine.governor import ResourceGovernor
from src.engine.phase_governor import PhaseBudgetGovernor
from tests.helpers.scenario import compile_world, run_scenario, run_with_control

pytestmark = [pytest.mark.domain("substrate"), pytest.mark.level("unit")]

WORLD = "frontier_living_world"
TICKS = 12
# Longer than the profile's tick budget, which these runs leave as it is.
SLOW_STEP_NS = int(PROD_SMALL.max_tick_budget_ms * 2 * 1_000_000)


def _hand_built() -> AuthoritativeState:
    hero = V2EntityBuilder(1).location(10.0, 10.0).identity(role=EntityRole.HERO).build()
    return AuthoritativeState(tick=0, seed=42, world_time=0, entities={1: hero})


def _later(state: AuthoritativeState) -> AuthoritativeState:
    return replace(state, world_time=999)


def _slow_the_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    ticker = itertools.count(0, SLOW_STEP_NS)
    monkeypatch.setattr(time, "perf_counter_ns", lambda: next(ticker))


def _budgets_seen(monkeypatch: pytest.MonkeyPatch, **runner_args) -> list:
    """The phase budgets the kernel chose on each tick of a run made under the slow clock."""
    seen = []
    original = PhaseBudgetGovernor.evaluate

    def spy(profile, signals, current_mode, current_tick, opt_profile=None):
        out = original(profile, signals, current_mode, current_tick, opt_profile)
        if signals is not None:  # the kernel's per-tick call; other callers pass no signals
            seen.append(out)
        return out

    with monkeypatch.context() as patched:
        patched.setattr(PhaseBudgetGovernor, "evaluate", staticmethod(spy))
        _slow_the_clock(patched)
        run_scenario(compile_world(WORLD), ticks=TICKS, observe=lambda s: s.tick, **runner_args)
    return seen


def test_a_default_run_has_the_same_final_hash_when_the_host_is_slow(monkeypatch):
    plain = run_scenario(compile_world(WORLD), ticks=TICKS, observe=lambda s: s.tick)
    with monkeypatch.context() as patched:
        _slow_the_clock(patched)
        slowed = run_scenario(compile_world(WORLD), ticks=TICKS, observe=lambda s: s.tick)
    assert slowed.final_hash == plain.final_hash


def test_positive_control_the_slow_clock_reaches_a_run_with_an_unpinned_governor(monkeypatch):
    pinned = _budgets_seen(monkeypatch)
    unpinned = _budgets_seen(monkeypatch, governor=ResourceGovernor)
    baseline = pinned[0]
    assert all(b == baseline for b in pinned)
    assert any(b.scan_policy != baseline.scan_policy or b.movement_budget < baseline.movement_budget for b in unpinned), (
        "the slow clock moved no budget, so the equal hashes above prove nothing"
    )


class _Rule:
    """A stand-in for one rule of the game that a control arm can switch off."""

    def __init__(self) -> None:
        self.on = True

    @contextmanager
    def off(self):
        self.on = False
        try:
            yield
        finally:
            self.on = True


def test_a_rule_is_off_in_the_control_arm_only_and_back_on_afterwards():
    rule, checked = _Rule(), []
    result = run_with_control(_hand_built, ticks=1, observe=lambda s: rule.on, trace=lambda s: rule.on,
                              stage_treatment=_later, control_rule_off=rule.off,
                              check_setup=lambda s, arm: checked.append((arm, s.world_time)) is None)
    assert result.treatment.observed is True and result.treatment.trace == (True,)
    assert result.control.observed is False and result.control.trace == (False,)
    assert result.control.initial_state.world_time == 999
    assert checked == [("treatment", 999), ("control", 999)]
    assert rule.on


def test_the_rule_is_back_on_when_the_control_arm_fails():
    rule = _Rule()

    def observe(state):
        if not rule.on:
            raise RuntimeError("the control arm failed")
        return state.tick

    with pytest.raises(RuntimeError, match="the control arm failed"):
        run_with_control(_hand_built, ticks=1, observe=observe, stage_treatment=_later, control_rule_off=rule.off,
                         check_setup=lambda s, arm: True)
    assert rule.on


def test_a_control_staging_and_a_rule_off_are_refused_before_anything_is_staged():
    built = []

    def build():
        built.append(True)
        return _hand_built()

    with pytest.raises(ValueError, match="one thing only"):
        run_with_control(build, ticks=1, observe=lambda s: s.tick, stage_treatment=_later, stage_control=_later,
                         control_rule_off=_Rule().off, check_setup=lambda s, arm: True)
    assert not built


@pytest.mark.parametrize("failing_arm", ["treatment", "control"])
@pytest.mark.parametrize("answer", [False, None, 1])
def test_a_failed_setup_check_names_the_arm_and_nothing_runs(failing_arm, answer):
    ran = []
    with pytest.raises(AssertionError, match=f"in the {failing_arm} arm"):
        run_with_control(_hand_built, ticks=1, observe=ran.append, trace=ran.append, stage_treatment=_later,
                         check_setup=lambda s, arm: answer if arm == failing_arm else True)
    assert not ran


def test_an_assertion_inside_the_setup_check_is_raised_again_with_the_arm_named():
    def check(state, arm):
        assert arm == "treatment", "the scene is not there"
        return True

    ran = []
    with pytest.raises(AssertionError, match="in the control arm: the scene is not there"):
        run_with_control(_hand_built, ticks=1, observe=ran.append, stage_treatment=_later, check_setup=check)
    assert not ran
