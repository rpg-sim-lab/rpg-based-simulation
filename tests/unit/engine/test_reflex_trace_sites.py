"""
tests/unit/engine/test_reflex_trace_sites.py
───────────────────────────────────────────────────────────────────────────────
TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED: the engine side. ``note_reflex`` is a pure pass-through, the decision is the
same with the trace on, off or failing, a flight is recorded once after the free-swing guard decides, and every reflex id has an emission site.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Tuple

import pytest

from src.core.active_goal_choice_trace import set_active_goal_choice_writer
from src.core.reflex_id import ReflexId, ReflexInput
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_reflex import note_reflex, reflex_gate_of_reason
from src.core.updates import EntityUpdate, TaskUpdate
from tests.unit.tactical.test_flight_weighs_free_swing import _scene

ENGINE = Path(__file__).resolve().parents[3] / "src" / "engine"


class _Spy:
    def __init__(self) -> None:
        self.calls: List[Tuple[Any, ...]] = []

    def write_reflex(self, *args: Any) -> None:
        self.calls.append(args)


class _Failing:
    def write_reflex(self, *args: Any) -> None:
        raise RuntimeError("writer down")


@pytest.fixture(autouse=True)
def _slot():
    set_active_goal_choice_writer(None)
    yield
    set_active_goal_choice_writer(None)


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
    for hp in (15, 18):  # withheld flight, and a flight that stands
        state, m = _scene(hp=hp, damage=17)
        off = _decide(state, m)
        set_active_goal_choice_writer(_Spy())
        on = _decide(state, m)
        set_active_goal_choice_writer(_Failing())
        failing = _decide(state, m)
        set_active_goal_choice_writer(None)
        assert off == on == failing


def test_a_flight_that_stands_is_recorded_once_as_the_flight():
    state, m = _scene(hp=18, damage=17)
    spy = _Spy()
    set_active_goal_choice_writer(spy)
    _decide(state, m)
    assert [c[2] for c in spy.calls] == [ReflexId.PANIC_RETREAT]


def test_a_withheld_flight_is_recorded_once_as_withheld_with_the_proposed_flight():
    state, m = _scene(hp=15, damage=17)
    spy = _Spy()
    set_active_goal_choice_writer(spy)
    _decide(state, m)
    assert [c[2] for c in spy.calls] == [ReflexId.FLIGHT_WITHHELD_FELT_LETHAL]
    inputs = {i.name: i.value for i in spy.calls[0][3]}
    assert inputs["proposed_flight"] == "PANIC_RETREAT" and inputs["felt_lethal_attacker_id"] == 24


def test_reflex_gate_of_reason_reads_the_stored_reason_and_shows_a_gap():
    seen = (ReflexInput("n", 1),)
    kite = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"reason": "KEEP_DISTANCE"}))
    assert reflex_gate_of_reason(kite, ReflexId.FLEE_THREAT, seen).reflex is ReflexId.KEEP_DISTANCE
    stand = reflex_gate_of_reason(EntityUpdate(entity_id=1), ReflexId.KEEP_WALKING, seen)
    assert stand.reflex is ReflexId.KEEP_WALKING and stand.inputs == seen
    odd = EntityUpdate(entity_id=1, task=TaskUpdate(work_kind_set="ENTITY_MOVE", payload_set={"reason": "SOMETHING_ELSE"}))
    gap = reflex_gate_of_reason(odd, ReflexId.FLEE_THREAT, seen)
    assert gap.reflex is ReflexId.UNMAPPED_REASON  # never relabelled as the caller's default
    assert gap.inputs == seen + (ReflexInput("raw_reason", "SOMETHING_ELSE"),)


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


def test_every_reason_the_avoid_and_notice_builders_can_produce_maps_to_a_reflex_id():
    from src.engine.tactical_reflex import REASON_TO_REFLEX

    avoid = (ENGINE / "tactical_avoid.py").read_text(encoding="utf-8")
    produced = set(re.findall(r'"(FLEE_THREAT|KEEP_DISTANCE)"', avoid[avoid.index("def avoid_what_can_eat_me"):avoid.index("def eat_at_hunger_corpse")]))
    hold = (ENGINE / "tactical_hold.py").read_text(encoding="utf-8")
    notice = hold[hold.index("def notice_unengaged_hostile"):]
    produced |= set(re.findall(r'"reason": "([A-Z_]+)"', notice))
    assert produced == {"FLEE_THREAT", "KEEP_DISTANCE", "KEEP_WALKING", "WATCH_HOSTILE", "AVOID_NO_ROUTE", "AVOID_HOSTILE"}
    assert produced <= set(REASON_TO_REFLEX), produced - set(REASON_TO_REFLEX)
    assert all(REASON_TO_REFLEX[r].value == r for r in produced)
