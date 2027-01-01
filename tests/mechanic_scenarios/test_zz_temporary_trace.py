"""Temporary trace; never in the last commit."""
from contextlib import nullcontext
from unittest import mock

from src.core.calendar import is_night
from src.engine.candidate_selector import MovementCandidateSelector
from src.engine.kernel import Kernel
from src.engine.scheduler import DeterministicScheduler
from src.engine.tactical import TacticalDecisionSystem
from tests.helpers.judgement import clock
from tests.helpers.swing import one_tick_swings, stamina_returns_between_blows
from tests.mechanic_scenarios import test_decision32_notice_and_decide as d32
from tests.mechanic_scenarios import test_entity_target_navigation_tracks_live_position_through_kernel as nav


def _chase_rows(setting):
    rows = []
    tick_once = Kernel.tick_once

    def traced(kernel):
        tick_once(kernel)
        me, foe = kernel.state.entities[nav.FIRST], kernel.state.entities[nav.SECOND]
        gap = int(abs(me.navigation.position[0] - foe.navigation.position[0]) + abs(me.navigation.position[1] - foe.navigation.position[1]))
        pursuit = nav._is_pursuit_tick(me, nav.SECOND)
        off = None if me.navigation.target is None else int(nav._off(me.navigation.target, foe.navigation.position))
        rows.append((kernel.state.tick, gap, round(me.stamina.current, 1), off, int(pursuit)))

    with one_tick_swings(), setting, mock.patch.object(Kernel, "tick_once", traced):
        nav._chase(nav.FIRST)
    return rows


def _body_rows():
    decisions, items, rows = set(), {}, []
    decide, critical = TacticalDecisionSystem.evaluate_entity_intent, DeterministicScheduler._critical_item

    def spy(st, entity, *a, **kw):
        if entity.id == 17:
            decisions.add(st.tick)
        return decide(st, entity, *a, **kw)

    def item(self, ent, state, *a, **kw):
        out = critical(self, ent, state, *a, **kw)
        if ent.id == 17:
            items[state.tick] = None if out is None else out.work_kind
        return out

    with mock.patch.object(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(spy)), mock.patch.object(DeterministicScheduler, "_critical_item", item):
        kernel = d32._kernel(d32.compile_world("urban_political", 45))
        try:
            for _ in range(122):
                st = kernel.state
                if st.tick >= 114:
                    e = st.entities[17]
                    near = MovementCandidateSelector.unengaged_adjacent_hostile(e, st.entities, MovementCandidateSelector.position_index(st.entities), context=clock(is_night(st.world_time), st.tick))
                    rows.append((st.tick, "near", near, e.task.work_kind, str(dict(e.task.payload))[:90], "action", str(e.action)[:160], "ready", round(e.combat.readiness), "stam", round(e.stamina.current, 1)))
                kernel.tick_once()
        finally:
            kernel.shutdown()
    return [row + ("item", items.get(row[0]), "decided", row[0] in decisions) for row in rows]


def test_trace():
    lines = [f"chase none  (tick, gap, stamina, target off, pursuit): {_chase_rows(nullcontext())[:34]}",
             f"chase returns: {_chase_rows(stamina_returns_between_blows())[:34]}"]
    lines += [f"body17 {row}" for row in _body_rows()]
    assert False, "\n" + "\n".join(lines)
