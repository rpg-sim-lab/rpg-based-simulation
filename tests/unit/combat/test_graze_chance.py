"""The chance that a blow only grazes a body: agility, the limit and the skill every body learns."""
from __future__ import annotations

import pytest

from src.content.blow_settings import graze_chance
from src.core.state import AttributeComponent

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]


@pytest.mark.parametrize(("agility", "chance"), [(3, 0.05), (5, 0.05), (15, 0.15), (60, 0.40)])
def test_agility_above_five_adds_up_to_the_limit(agility, chance):
    assert graze_chance(AttributeComponent(agility=agility)) == pytest.approx(chance)


def test_the_limit_holds_after_skills_and_traits():
    body = AttributeComponent(agility=15)

    assert graze_chance(body, learned_skills={"swift_reflexes"}) == pytest.approx(0.20)
    assert graze_chance(body, traits={"Quick"}) == pytest.approx(0.17)
    assert graze_chance(AttributeComponent(agility=60), learned_skills={"swift_reflexes"}, traits={"Quick"}) == pytest.approx(0.40)
