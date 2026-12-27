"""SOC-06: who can understand whom."""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.engine.understanding import can_understand

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]


def _body(i, kind, profile=None):
    builder = V2EntityBuilder(i).kind(kind)
    return (builder.identity(properties={"cognition_profile_id": profile}) if profile else builder).build()


@pytest.mark.parametrize("a, b, can", [
    ("human", "goblin", True),                        # two speakers of different kinds
    ("human", "human", True),
    ("wolf", "human", False),                         # an animal and a person
    ("wolf", "wolf", True),                           # one cooperating kind
    ("wolf", "spider", False),                        # two cooperating kinds that are not one
    ("human", "no_such_kind", False),                 # no profile
])
def test_who_understands_whom_both_ways(a, b, can):
    first, second = _body(1, a), _body(2, b)
    assert can_understand(first, second) is can and can_understand(second, first) is can


def test_the_bodys_own_profile_is_read_before_its_species():
    assert not can_understand(_body(1, "human", "instinctive_animal"), _body(2, "goblin"))
    assert can_understand(_body(1, "wolf", "practical_humanoid"), _body(2, "goblin"))
