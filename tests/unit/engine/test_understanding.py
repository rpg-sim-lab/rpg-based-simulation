"""SOC-06: who can understand whom."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.content.schema import CognitionProfileDefinition
from src.core.builder import V2EntityBuilder
from src.engine.behavior_consumers import get_cognition_profile_definition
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
])
def test_who_understands_whom_both_ways(a, b, can):
    first, second = _body(1, a), _body(2, b)
    assert can_understand(first, second) is can and can_understand(second, first) is can


def test_the_bodys_own_profile_is_read_before_its_species():
    assert not can_understand(_body(1, "human", "instinctive_animal"), _body(2, "goblin"))
    assert can_understand(_body(1, "wolf", "practical_humanoid"), _body(2, "goblin"))


@pytest.mark.parametrize("body", [_body(2, "human", "no_such_profile")])
def test_a_profile_that_does_not_resolve_raises(body):
    for first, second in ((_body(1, "human"), body), (body, _body(1, "human"))):
        with pytest.raises(ValueError, match="no cognition profile resolves"):
            can_understand(first, second)


def test_a_body_with_no_species_understands_no_one():
    nameless = _body(2, "no_such_kind")
    assert not can_understand(_body(1, "human"), nameless)
    assert not can_understand(nameless, _body(1, "human"))


def test_an_unknown_language_word_fails_at_load():
    record = get_cognition_profile_definition("practical_humanoid").model_dump()
    CognitionProfileDefinition.model_validate(record)
    with pytest.raises(ValidationError, match="language_capacity"):
        CognitionProfileDefinition.model_validate(record | {"language_capacity": "fluent"})
