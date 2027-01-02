"""The birth trait rule and its record (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR): the draw on given draws, the kinds, the refusals and what is kept.

No trait changes a stat here: that is the next step of the plan.
"""
from __future__ import annotations

from collections import Counter
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from src.content.progression_settings import (
    PROGRESSION_SETTINGS_ID,
    progression_settings,
)
from src.content.repository import CatalogRepository, check_trait_kinds
from src.content.settings_schema import (
    ATTRIBUTE_NAMES,
    ProgressionSettingsDefinition,
    ProgressionSettingsError,
)
from src.content_semantics.birth_talent import (
    child_gift,
    own_gift,
    require_known_gift,
    traits_of_draws,
)
from src.core.birth_gift import BirthGift, UnknownBirthTraitError

pytestmark = [pytest.mark.domain("progression"), pytest.mark.level("unit")]

FIRST_FOUR = ("strong_arms", "thick_hide", "thin_skin", "big_frame")
NEVER = 0.99  # a draw no chance of the four hits


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


@pytest.fixture(scope="module")
def settings(catalog):
    return progression_settings(catalog)


@pytest.fixture(scope="module")
def values(catalog):
    return catalog.progression_settings[PROGRESSION_SETTINGS_ID].model_dump()


def _changed(values, **change):
    record = ProgressionSettingsDefinition(**{**values, **change})
    return progression_settings(SimpleNamespace(progression_settings={PROGRESSION_SETTINGS_ID: record}))


def _row(values, trait, **change):
    return {**next(row for row in values["birth_traits"] if row["id"] == trait), **change}


def _draws(**hits):
    """``draw(sub_id)`` with ``hits`` = {"<draw number>_<place>": value}; every other draw misses."""
    at = {}
    for key, value in hits.items():
        number, place = (int(part) for part in key.removeprefix("d").split("_"))
        at[256 * (3 * number + place)] = value
    return lambda sub_id: at.get(sub_id, NEVER)


def _gift(*traits):
    return BirthGift("common", traits)


def test_the_data_holds_the_first_four(settings):
    assert [(r.id, r.stat, r.share, r.score, r.appears, r.handed_on, r.kinds, r.draw) for r in settings.birth_traits] == [
        ("strong_arms", "physical_attack", 0.10, 6, 0.03, 0.30, (), 10),
        ("thick_hide", "physical_defence", 0.25, 9, 0.03, 0.30, (), 11),
        ("thin_skin", "physical_defence", -0.25, -9, 0.03, 0.30, (), 12),
        ("big_frame", "largest_health", 0.15, 7, 0.03, 0.30, (), 13),
    ]
    assert settings.most_traits == 3


def test_20000_bodies_have_each_trait_about_3_in_100_and_never_two_on_one_stat(settings):
    gifts = [own_gift(42, body_id, "human", settings).traits for body_id in range(1, 20001)]
    counts = Counter(trait for traits in gifts for trait in traits)
    for trait in FIRST_FOUR:
        assert 400 <= counts[trait] <= 800, (trait, counts[trait])
    assert not any({"thick_hide", "thin_skin"} <= set(traits) for traits in gifts)


def test_one_carrier_parent_gives_it_to_about_32_in_100(settings):
    children = [child_gift((_gift("strong_arms"), None), 42, child, "human", settings).traits for child in range(1, 20001)]
    assert 0.30 <= sum("strong_arms" in traits for traits in children) / len(children) <= 0.34


@pytest.mark.parametrize("thick, thin, taken", [(0.01, 0.02, "thick_hide"), (0.02, 0.01, "thin_skin")])
def test_the_smaller_draw_over_its_chance_wins_a_stat(settings, thick, thin, taken):
    assert traits_of_draws("human", (None, None), _draws(d11_0=thick, d12_0=thin), settings) == (taken,)


def test_a_handed_on_hit_is_weighed_by_its_own_chance(settings):
    # thick hide appears at 0.015 of 0.03 (half of the chance); thin skin is the mother's at 0.06 of 0.30 (a fifth), so it wins on the larger draw
    assert traits_of_draws("human", (_gift("thin_skin"), None), _draws(d11_0=0.015, d12_1=0.06), settings) == ("thin_skin",)


def test_a_parent_who_lacks_a_trait_hands_on_nothing(settings):
    both = _draws(d10_1=0.0, d10_2=0.0)
    assert traits_of_draws("human", (None, None), both, settings) == ()
    assert traits_of_draws("human", (_gift(), _gift("big_frame")), both, settings) == ()
    assert traits_of_draws("human", (None, _gift("strong_arms")), both, settings) == ("strong_arms",)


def test_the_order_of_the_rows_changes_nothing(settings, values):
    turned = _changed(values, birth_traits=list(reversed(values["birth_traits"])))
    for body_id in range(1, 2001):
        assert own_gift(42, body_id, "human", turned).traits == own_gift(42, body_id, "human", settings).traits


def test_most_traits_caps_and_the_taken_ids_are_in_draw_order(settings, values):
    draw = _draws(d13_0=0.001, d11_0=0.002, d10_0=0.003)
    assert traits_of_draws("human", (None, None), draw, settings) == ("strong_arms", "thick_hide", "big_frame")
    assert traits_of_draws("human", (None, None), draw, _changed(values, most_traits=1)) == ("big_frame",)


def test_a_fifth_row_changes_no_draw_of_the_first_four(settings, values):
    fifth = _row(values, "strong_arms", id="fifth", draw=14, appears=0.5)
    more = _changed(values, birth_traits=[*values["birth_traits"], fifth])

    def others(body_id, rules):
        return [t for t in own_gift(42, body_id, "human", rules).traits if t not in ("strong_arms", "fifth")]

    for body_id in range(1, 20001):
        assert others(body_id, more) == others(body_id, settings)


def test_a_row_for_one_kind_never_appears_or_is_handed_on_to_another(values):
    only_wolves = _changed(values, birth_traits=[_row(values, "strong_arms", kinds=["wolf"])])
    everything = _draws(d10_0=0.0, d10_1=0.0)
    assert traits_of_draws("human", (_gift("strong_arms"), None), everything, only_wolves) == ()
    assert traits_of_draws("wolf", (_gift("strong_arms"), None), everything, only_wolves) == ("strong_arms",)


def test_the_draws_of_levels_talent_and_traits_never_meet():
    levels = {256 * (index + 1) + purpose for index in range(len(ATTRIBUTE_NAMES)) for purpose in range(3)}  # level_up_choice._draw
    talent = {4096, 4352, 4608}
    traits = {256 * (3 * number + place) for number in range(7, 85) for place in range(3)}
    assert len(ATTRIBUTE_NAMES) == 9 and max(levels) <= 2306
    assert not levels & talent and not levels & traits and not talent & traits
    assert min(traits) == 5376 and max(traits) < 65536


def test_a_seed_and_a_number_give_the_same_traits_again(settings):
    first = [own_gift(42, body_id, "human", settings) for body_id in range(1, 501)]
    assert first == [own_gift(42, body_id, "human", settings) for body_id in range(1, 501)]
    assert any(gift.traits for gift in first)


@pytest.mark.parametrize("change, names", [
    ({"id": "thick_hide"}, "two rows of one id.*thick_hide"),
    ({"draw": 11}, "two rows of one draw.*'strong_arms', 'thick_hide'"),
    ({"stat": "speed"}, r"birth_traits\.0\.stat"),
    ({"share": -1.0}, r"birth_traits\.0\.share"),
    ({"appears": 1.5}, r"birth_traits\.0\.appears"),
    ({"handed_on": -0.1}, r"birth_traits\.0\.handed_on"),
    ({"draw": 6}, r"birth_traits\.0\.draw"),
    ({"draw": 85}, r"birth_traits\.0\.draw"),
])
def test_a_bad_trait_row_is_refused_and_named(values, change, names):
    rows = [_row(values, "strong_arms", **change), *values["birth_traits"][1:]]
    with pytest.raises(ValidationError, match=names):
        _changed(values, birth_traits=rows)


def test_a_row_without_a_draw_number_is_refused(values):
    row = {key: value for key, value in values["birth_traits"][0].items() if key != "draw"}
    with pytest.raises(ValidationError, match=r"birth_traits\.0\.draw"):
        _changed(values, birth_traits=[row])


def test_a_row_for_an_undeclared_kind_is_refused_by_name_at_load(catalog, values):
    record = ProgressionSettingsDefinition(**{**values, "birth_traits": [_row(values, "big_frame", kinds=["giant"])]})
    with pytest.raises(ProgressionSettingsError, match="'big_frame'.*giant"):
        check_trait_kinds(SimpleNamespace(progression_settings={PROGRESSION_SETTINGS_ID: record}, species=catalog.species))


def test_an_unknown_trait_is_refused_by_name(settings):
    require_known_gift(_gift("strong_arms"), "entity 1", settings.birth_talent, settings.birth_traits)
    with pytest.raises(UnknownBirthTraitError, match="'wings' on entity 1"):
        require_known_gift(_gift("strong_arms", "wings"), "entity 1", settings.birth_talent, settings.birth_traits)


def test_two_saved_traits_on_one_stat_are_refused(settings):
    """A save from before a row changed its stat can hold such a pair; it is refused where the gift is checked, not at the body's next derivation."""
    with pytest.raises(UnknownBirthTraitError, match="share one stat"):
        require_known_gift(_gift("thick_hide", "thin_skin"), "entity 1", settings.birth_talent, settings.birth_traits)
