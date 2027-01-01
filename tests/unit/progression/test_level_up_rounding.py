"""
TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS

The number that rounds a level's points differs by body, attribute and level, so a push too small for a whole point shows over the levels.
The control of each claim holds that number still at 0.5, the fixed value before.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.progression_settings import progression_settings
from src.core.builder import V2EntityBuilder
from src.core.enums import LevelUpReason
from src.core.state import PersonalityComponent, WoundState
from src.engine.level_up_choice import _roundings, choose_level_up_growth
from src.platform.rng import DeterministicRNG
from tests.helpers.level_up import hold_rounding_still

OPEN = ("strength", "vitality", "endurance", "agility", "perception", "spirit")
LEVELS = 5
BODIES = range(1, 301)
AVERAGED = range(1, 3001)


def _body(entity_id: int, bravery: float = 0.5):
    return (V2EntityBuilder(entity_id).kind("human").location(0.0, 0.0)
            .identity(evolution_level=1, personality=PersonalityComponent(bravery=bravery))
            .aptitude(vit_apt=1.0, str_apt=1.0, end_apt=1.0, agi_apt=1.0).lifecycle(active=True).build())


def _points(body, settings=None, levels: int = LEVELS):
    return dict(choose_level_up_growth(body, settings or progression_settings(), 1, levels).points)


def _averages(settings=None, bravery: float = 0.5, bodies: range = BODIES):
    grown = [_points(_body(i, bravery), settings) for i in bodies]
    return {a: sum(points[a] for points in grown) / len(grown) for a in OPEN}


def _pushed(temperament=None, wounds=None):
    """The settings with only the given lasting pushes, at full strength for every kind: a bravery of 1 reads temperament as 1."""
    settings = progression_settings()
    rules = settings.level_up_choice
    push = {reason: dict.fromkeys(row, 0.0) for reason, row in rules.push.items()}
    push[LevelUpReason.TEMPERAMENT].update(temperament or {})
    push[LevelUpReason.WOUNDS].update(wounds or {})
    on = {LevelUpReason.TEMPERAMENT: 1.0, LevelUpReason.WOUNDS: 1.0}
    wits = {band: {**dict.fromkeys(row, 0.0), **on} for band, row in rules.wits.items()}
    return replace(settings, level_up_choice=replace(rules, push=push, wits=wits))


def test_the_averages_stay_as_with_the_fixed_number(monkeypatch):
    """Over 3000 bodies: over 300 the two averages of agility and of perception came out 0.21 and 0.23 apart, by which bodies were drawn."""
    stepped = _averages(bodies=AVERAGED)
    hold_rounding_still(monkeypatch)
    still = _averages(bodies=AVERAGED)
    assert all(stepped[a] == pytest.approx(still[a], abs=0.2) for a in OPEN), (stepped, still)


def _spirit_with_and_without_a_small_push():
    return tuple(_averages(_pushed(temperament={"spirit": by}), bravery=1.0)["spirit"] for by in (0.2, 0.0))


def test_a_small_lasting_push_on_spirit_shows_in_the_average():
    pushed, plain = _spirit_with_and_without_a_small_push()
    assert pushed > plain + 0.3, (pushed, plain)


def test_control_with_the_fixed_number_the_same_push_does_not_show(monkeypatch):
    hold_rounding_still(monkeypatch)
    pushed, plain = _spirit_with_and_without_a_small_push()
    assert pushed == plain, (pushed, plain)


def _share_with_the_usual_spirit() -> float:
    """The share of the bodies, with the data's reasons, that got exactly spirit's usual 5 points over five levels."""
    return sum(_points(_body(i))["spirit"] == LEVELS for i in BODIES) / len(BODIES)


def test_far_fewer_bodies_end_with_exactly_the_usual_spirit(monkeypatch):
    stepped = _share_with_the_usual_spirit()
    hold_rounding_still(monkeypatch)
    still = _share_with_the_usual_spirit()
    assert stepped < 0.5 < still, (stepped, still)


def test_five_levels_at_once_place_the_same_points_as_five_one_by_one():
    for entity_id in range(1, 31):
        start = body = _body(entity_id)
        for _ in range(LEVELS):
            gained = _points(body, levels=1)
            body = replace(body, identity=replace(body.identity, evolution_level=body.identity.evolution_level + 1),
                           attributes=replace(body.attributes, **{a: getattr(body.attributes, a) + gained[a] for a in OPEN}))
        together = _points(start)
        assert together == {a: getattr(body.attributes, a) - getattr(start.attributes, a) for a in OPEN}
        assert sum(together.values()) == 12 * LEVELS


def test_the_number_is_stepped_by_the_level_and_never_under_the_least():
    rules = progression_settings().level_up_choice
    rng = DeterministicRNG(7)
    first, second = (_roundings(rng, rules, 3, level) for level in (2, 3))
    assert tuple(first) == OPEN
    for attribute in OPEN:
        assert rules.rounding_least <= first[attribute] < 1.0
        if min(first[attribute], second[attribute]) > rules.rounding_least:
            assert second[attribute] == pytest.approx((first[attribute] + rules.rounding_step) % 1.0)
    floored = _roundings(rng, replace(rules, rounding_least=0.99), 3, 2)
    assert all(value >= 0.99 for value in floored.values())


def test_a_point_only_the_rounding_gave_is_not_put_down_to_a_reason():
    """Wounds push vitality a little, but bravery pushes strength so much more that the weights ask for less than vitality's share of 3.
    A body that gets a fourth point there got it from the rounding, so the wounds are not named for it."""
    settings = _pushed(temperament={"strength": 0.9}, wounds={"vitality": 0.28})
    wounded = tuple(WoundState(id=f"w{i}", kind="SLASH", severity=0.5, tick_inflicted=1, healed=False) for i in range(3))
    rounded_up = []
    for entity_id in BODIES:
        body = _body(entity_id, bravery=1.0)
        growth = choose_level_up_growth(replace(body, combat=replace(body.combat, wounds=wounded)), settings, 1, 1)
        if dict(growth.points)["vitality"] > 3:
            rounded_up.append(growth.reasons)
    assert rounded_up
    assert all(named.attribute != "vitality" for reasons in rounded_up for named in reasons), rounded_up


def test_no_reason_is_given_when_the_rounding_alone_gave_every_extra_point():
    """Every reason names an attribute that got more than its share, also with the stepped rounding; some levels give points nobody asked for."""
    share = progression_settings().attribute_gain_per_level
    unnamed = 0
    for entity_id in AVERAGED:
        growth = choose_level_up_growth(_body(entity_id, bravery=(entity_id % 5) / 4), progression_settings(), 1, 1)
        points = dict(growth.points)
        over = {a for a in OPEN if points[a] > share[a]}
        if over:
            assert all(named.attribute in over for named in growth.reasons), (entity_id, points, growth.reasons)
            unnamed += not growth.reasons
    assert unnamed
