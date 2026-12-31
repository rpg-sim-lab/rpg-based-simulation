"""
tests/unit/engine/test_reflex_trace_sites.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED: the engine side. ``note_reflex`` is a pure pass-through, the decision is the
same with the trace on, off or failing, each comparison is recorded once beside the reflex of the action taken, and every reflex id has an emission site.
"""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from typing import Any, List, Tuple

import pytest

from src.core.active_goal_choice_trace import set_active_goal_choice_writer
from src.core.held_intent import HeldAction
from src.core.reflex_id import ReflexId, ReflexInput
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_reflex import note_reflex
from src.core.updates import EntityUpdate
from tests.unit.tactical.test_no_strike_on_sight_and_the_lethal_blow import HUNTER, MERCHANT, _equalise, _scene

ENGINE = Path(__file__).resolve().parents[3] / "src" / "engine"


class _Spy:
    def __init__(self) -> None:
        self.calls: List[Tuple[Any, ...]] = []
        self.rows: List[Any] = []

    def write_reflex(self, *args: Any) -> None:
        self.calls.append(args)

    def write_comparison(self, row: Any) -> None:
        self.rows.append(row)


class _Failing:
    def write_reflex(self, *args: Any) -> None:
        raise RuntimeError("writer down")

    def write_comparison(self, row: Any) -> None:
        raise RuntimeError("writer down")


@pytest.fixture(autouse=True)
def _slot():
    set_active_goal_choice_writer(None)
    yield
    set_active_goal_choice_writer(None)


def _equal_scene(hp):
    """The raider made the merchant's equal and given a troll's slow legs (1.75 ticks a tile to 1.25, so no blow on the way), so the flight wins the comparison."""
    state, m = _scene(hp=hp, damage=17)
    return _equalise(state, m, replace(state.entities[HUNTER], kind="troll"), worn=True)


def _decide(state, entity):
    return TacticalDecisionSystem.evaluate_entity_intent(state, entity)


def test_note_reflex_returns_the_update_itself_with_no_writer_a_spy_and_a_failing_writer():
    state, m = _scene()
    update = EntityUpdate(entity_id=m.id)
    assert note_reflex(state, m, ReflexId.COLLAPSE, (), update) is update
    set_active_goal_choice_writer(_Spy())
    assert note_reflex(state, m, ReflexId.COLLAPSE, (), update) is update
    set_active_goal_choice_writer(_Failing())
    assert note_reflex(state, m, ReflexId.COLLAPSE, (), update) is update


def test_note_reflex_passes_tick_entity_reflex_inputs_and_the_current_project():
    state, m = _scene()
    spy = _Spy()
    set_active_goal_choice_writer(spy)
    note_reflex(state, m, ReflexId.KITING, (ReflexInput("d", 1),), None)
    (tick, entity_id, reflex, inputs, preempted), = spy.calls
    kind, project_id = preempted.kind, preempted.project_id
    assert (tick, entity_id, reflex, inputs) == (state.tick, m.id, ReflexId.KITING, (ReflexInput("d", 1),))
    strat = m.strategic
    assert project_id == strat.current_project_id
    assert (kind is None) == (not strat.current_project_id or strat.current_project_id not in strat.projects)


def test_the_decision_is_identical_with_the_trace_off_on_and_failing():
    for state, m in (_equal_scene(18), _scene(hp=18, damage=17)):  # a flight, and a strike
        off = _decide(state, m)
        set_active_goal_choice_writer(_Spy())
        on = _decide(state, m)
        set_active_goal_choice_writer(_Failing())
        failing = _decide(state, m)
        set_active_goal_choice_writer(None)
        assert off == on == failing


def _traced(state, entity):
    spy = _Spy()
    set_active_goal_choice_writer(spy)
    _decide(state, entity)
    return spy


def test_a_won_flight_writes_one_comparison_and_the_flight_reflex():
    state, m = _equal_scene(18)
    spy = _traced(state, m)
    assert [c[2] for c in spy.calls] == [ReflexId.FLEE_THREAT]
    (row,) = spy.rows
    assert row["winner"] == HeldAction.FLEE.value
    assert (row["tick"], row["entity_id"]) == (state.tick, MERCHANT)
    assert row["danger"] > 0 and row["threats"] and all({"id", "standing", "band_gap"} <= set(t) for t in row["threats"])
    assert all({"action", "terms", "head_start", "bid", "total"} <= set(p) for p in row["proposals"])


def test_a_won_strike_writes_one_comparison_with_the_strike_as_winner():
    state, m = _scene(hp=18, damage=17)
    spy = _traced(state, m)
    assert [c[2] for c in spy.calls] == [ReflexId.ATTACK_ENGAGE]
    (row,) = spy.rows
    assert row["winner"] == HeldAction.STRIKE.value


def test_nothing_to_compare_writes_no_comparison():
    state, m = _scene(hp=18, damage=17)
    object.__setattr__(state, "entities", {MERCHANT: m})  # alone: no danger and no chosen fight in view
    assert _traced(state, m).rows == []


def _engine_source() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(ENGINE.glob("*.py")))


@pytest.mark.parametrize("reflex", list(ReflexId), ids=lambda r: r.value)
def test_every_reflex_id_has_an_emission_site_in_the_engine(reflex):
    """Completeness: a member nothing can emit is a path the inventory lists but the trace never records. A reflex named only by a stored ``reason``
    (read back through ``reflex_of_reason``) counts when its reason literal is in the engine."""
    source = _engine_source()
    named = re.search(rf"ReflexId\.{reflex.value}\b", source) is not None
    by_reason = f'"reason": "{reflex.value}"' in source
    assert named or by_reason, reflex
