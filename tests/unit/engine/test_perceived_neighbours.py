"""perceived_neighbours: radius pre-filter -> sense gate -> saliency top-k (PERC-02, TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION).

The view and the gate are replaced by stubs: this pins the ORDER and the flags of the query, not the gate's own scoring (tests/unit/world/test_perc02a_senses_signals_night.py).
"""
from types import SimpleNamespace

import pytest

from src.engine import perceived_neighbours as pn


def _body(eid, x, *, alive=True):
    return SimpleNamespace(
        id=eid,
        combat=SimpleNamespace(alive=alive),
        navigation=SimpleNamespace(position=(float(x), 0.0), lodged_in=None),
        social=SimpleNamespace(nemesis_ids=(), grudge_history={}),
        task=SimpleNamespace(payload={}),
    )


@pytest.fixture
def world(monkeypatch):
    """A subject at x=0 with neighbours at x=1..8; ``unseen`` is the set of ids the stub gate refuses."""
    ctx = SimpleNamespace(unseen=set(), calls=[], view=[])
    subject = _body(100, 0)
    ctx.subject = subject
    ctx.state = SimpleNamespace(world_time=0, tick=7)

    def fake_view(state, subj, radius=10.0):
        ctx.view_radius = radius
        return [(b.id, b) for b in ctx.view]

    def fake_perceives(subj, other, *, night, tick, include_dead=False):
        ctx.calls.append((other.id, night, tick, include_dead))
        if other.id in ctx.unseen:
            return False
        return include_dead or other.combat.alive

    monkeypatch.setattr(pn.SimulationDomainLogic, "get_neighbor_view", staticmethod(fake_view))
    monkeypatch.setattr(pn, "perceives", fake_perceives)
    monkeypatch.setattr(pn.SensoryFilter, "filter_saliency", staticmethod(lambda subj, nb, max_targets=5: [b for _, b in sorted(nb, key=lambda t: abs(t[1].navigation.position[0]))][:max_targets]))
    return ctx


def test_radius_is_passed_to_the_view(world):
    world.view = [_body(1, 1)]
    pn.perceived_neighbours(world.subject, world.state, 3.0)
    assert world.view_radius == 3.0


def test_a_body_no_sense_reaches_is_absent_however_close(world):
    world.view = [_body(1, 1), _body(2, 2)]
    world.unseen = {1}
    assert [b.id for b in pn.perceived_neighbours(world.subject, world.state)] == [2]


def test_saliency_cap_counts_perceived_bodies_only(world):
    world.view = [_body(i, i) for i in range(1, 9)]
    world.unseen = {1, 2, 3}
    got = pn.perceived_neighbours(world.subject, world.state, max_targets=3)
    assert [b.id for b in got] == [4, 5, 6]  # the unseen near bodies take no slot


def test_the_dead_are_absent_by_default_and_present_with_include_dead(world):
    world.view = [_body(1, 1, alive=False), _body(2, 2)]
    assert [b.id for b in pn.perceived_neighbours(world.subject, world.state)] == [2]
    assert [b.id for b in pn.perceived_neighbours(world.subject, world.state, include_dead=True)] == [1, 2]


def test_include_dead_still_applies_the_gate(world):
    world.view = [_body(1, 1, alive=False)]
    world.unseen = {1}
    assert pn.perceived_neighbours(world.subject, world.state, include_dead=True) == []


def test_the_gate_gets_the_states_tick_and_night(world):
    world.view = [_body(1, 1)]
    pn.perceived_neighbours(world.subject, world.state)
    assert world.calls and all(c[2] == 7 for c in world.calls)
