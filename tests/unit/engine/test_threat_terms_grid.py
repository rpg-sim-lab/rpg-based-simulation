"""The present-threat terms over a grid of situations (TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES).

Written and run on the code before the move, then left unchanged: ``_terms`` asks whichever function the tree has."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from tests.helpers.judgement import clock


def _terms(subject, hostiles, state):
    try:
        from src.engine.decision.threat_reading import read_threats
    except ImportError:  # the tree before the move
        from src.engine.tactical_threat import present_threat_terms
        return [t.value for t in present_threat_terms(subject, hostiles, state)]
    return [t.value for t in read_threats(subject, hostiles, state).terms]


def _body(eid, faction, x, *, hp=100):
    return (V2EntityBuilder(eid).kind("hero" if faction == Faction.HERO_GUILD else "monster").location(float(x), 0.0).identity(faction=faction)
            .combat(hp=hp, max_hp=100, alive=True, tactical_role="VANGUARD", readiness=100.0).lifecycle(active=True).build())


def _me(hp=100):
    return _body(1, Faction.HERO_GUILD, 0, hp=hp)


def _foe(x, eid=2, *, was_at=None):
    foe = _body(eid, Faction.MONSTER_HORDE, x)
    if was_at is not None:
        foe = replace(foe, navigation=replace(foe.navigation, last_position=(float(was_at), 0.0), last_moved_tick=0))
    return foe


def _struck(me):
    return replace(me, combat=replace(me.combat, last_hit_tick=1, last_hit_attackers=(2,)))


ALL_FIVE = [_foe(1), _foe(4, eid=3, was_at=6)]  # the adjacent one struck the subject, the other is closing, both are near


ROWS = [
    ("all_five", _struck(_me(hp=60)), ALL_FIVE, ["WOUNDED", "ADJACENT", "TARGETED", "CLOSING", "OUTMATCHED"]),
    ("all_five_reversed_list", _struck(_me(hp=60)), ALL_FIVE[::-1], ["WOUNDED", "ADJACENT", "TARGETED", "CLOSING", "OUTMATCHED"]),
    ("wounded_alone", _me(hp=60), [_foe(8)], ["WOUNDED"]),
    ("idle_far_hostile", _me(), [_foe(8)], []),
    ("adjacent", _me(), [_foe(1)], ["ADJACENT"]),
    ("coming", _struck(_me()), [_foe(8)], ["TARGETED"]),
    ("closing", _me(), [_foe(4, was_at=6)], ["TARGETED", "CLOSING"]),
    ("one_equal_near", _me(), [_foe(3)], []),
    ("two_equal_near", _me(), [_foe(3), _foe(4, eid=3)], ["OUTMATCHED"]),
    ("no_hostiles", _me(), [], []),
    ("no_hostiles_wounded", _me(hp=60), [], ["WOUNDED"]),
]


@pytest.mark.parametrize("subject, hostiles, expected", [r[1:] for r in ROWS], ids=[r[0] for r in ROWS])
def test_the_terms_for_each_situation(subject, hostiles, expected):
    assert _terms(subject, hostiles, clock(tick=1)) == expected
