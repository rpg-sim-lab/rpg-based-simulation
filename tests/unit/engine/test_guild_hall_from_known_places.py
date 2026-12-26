"""A body joins a guild only through a hall it remembers, and a hall that does not serve it takes no join
(TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS)."""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.core.cognition import PlaceSign
from src.core.enums import Faction
from src.engine.serves import sign_serves


def _body(kind: str = "human"):
    return V2EntityBuilder(1).kind(kind).identity(occupation="hero", faction=Faction.HERO_GUILD).location(50.0, 50.0).build()


@pytest.mark.parametrize("holder, expected", [(None, True), ("hero_guild", True), ("monster_horde", False)])
def test_a_sign_serves_unless_its_holder_is_hostile(holder, expected):
    assert sign_serves(_body(), PlaceSign(holder=holder)) is expected


def test_the_same_sign_serves_a_person_and_not_a_wolf():
    sign = PlaceSign(holder=None)
    assert sign_serves(_body("human"), sign)
    assert not sign_serves(_body("wolf"), sign)
