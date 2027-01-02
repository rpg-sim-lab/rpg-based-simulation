"""A kind's own strike is its skill row's factor on Attack and nothing else: no weapon number of its own and no strength of the normal attack's row
(TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY; Bible 02)."""
import dataclasses

import pytest

from src.engine.blow_choice import known_blows
from src.engine.combat import CombatResolutionSystem
from tests.helpers.entities import make_entity

DEFENCE = 4.0


def _damage_by_blow(kind, atk, *skills):
    body = make_entity(1, kind=kind, atk=atk)
    body = dataclasses.replace(body, identity=dataclasses.replace(body.identity, learned_skills=list(skills)))
    return {blow.skill.id if blow.skill else "plain": CombatResolutionSystem.damage_from(blow.attack, DEFENCE) for blow in known_blows(body)}


@pytest.mark.parametrize("kind, atk, skills, expected", [
    ("wolf", 12, ("bite",), {"plain": 6, "bite": 12}),
    ("orc", 18, ("HEAVY_STRIKE",), {"plain": 12, "HEAVY_STRIKE": 28}),
    ("orc", 18, ("HEAVY_STRIKE", "power_strike"), {"plain": 12, "HEAVY_STRIKE": 28, "power_strike": 20}),
], ids=["wolf", "orc", "orc_with_both"])
def test_a_strike_is_the_shared_formula_with_the_skills_factor(kind, atk, skills, expected):
    assert _damage_by_blow(kind, atk, *skills) == expected
