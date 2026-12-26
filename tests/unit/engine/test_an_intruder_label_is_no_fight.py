"""TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON: the two hostile lists ask the pair's real engagement, so a body whose only
label is "intruder" is listed once it is coming for the subject or has hit it, and not while it only stands there."""
from dataclasses import replace

import pytest

from src.core.state import NavigationComponent
from src.engine.perceived_neighbours import perceived_hostiles
from src.engine.tactical_threat import perceived_threats
from tests.unit.combat.test_tactical_destinations import _entity, _state

# Observer faction and the other's: each pair is hostile by the intruder label alone.
PAIRS = [("wild_beast_pack", "town_council"), ("swamp_tribe", "merchant_league")]


def _body(eid, faction, pos):
    body = _entity(eid, pos=pos)
    return replace(body, identity=replace(body.identity, properties={**body.identity.properties, "faction_id": faction}))


def _listed(me, other):
    state = _state(me, other)
    return ([b.id for b in perceived_threats(me, [other], state.tick)], [b.id for b in perceived_hostiles(me, state)])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_a_stranger_that_only_stands_there_is_on_neither_list(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 28.0))
    assert _listed(me, other) == ([], [])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_one_that_closes_in_is_on_both(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 23.0))
    other = replace(other, navigation=NavigationComponent(position=(20.0, 23.0), last_position=(20.0, 24.0), last_move_tick=0))
    assert _listed(me, other) == ([2], [2])


@pytest.mark.parametrize("observer,stranger", PAIRS)
def test_one_that_struck_is_on_both(observer, stranger):
    me = _body(1, observer, (20.0, 20.0))
    other = _body(2, stranger, (20.0, 26.0))
    me = replace(me, combat=replace(me.combat, last_hit_attackers=(2,), last_hit_damages=(3,), last_hit_tick=0))
    assert _listed(me, other) == ([2], [2])
