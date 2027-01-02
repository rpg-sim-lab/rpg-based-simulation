"""The birth talent rule on its own (TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND): the odds, the family rule, the draws and the settings' refusals.

Expected ranks are written by hand. The own roll's bounds in data are 600, 850, 960, 995 of 1,000.
"""
from __future__ import annotations

from collections import Counter
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from src.content.progression_settings import PROGRESSION_SETTINGS_ID, progression_settings
from src.content.repository import CatalogRepository
from src.content.settings_schema import ProgressionSettingsDefinition
from src.core.birth_gift import BirthGift, UnknownBirthRankError
from src.core.builder import V2EntityBuilder
from src.core.enums import Domain
from src.platform.rng import DeterministicRNG
from src.content_semantics.birth_talent import (
    child_gift,
    extra_points,
    gift_from_family,
    own_gift,
    potential,
    rank_of_draw,
    with_birth_gift,
)

# Own-roll draws that fall on each rank.
COMMON_DRAW, PROMISING_DRAW, GIFTED_DRAW, EXCELLENT_DRAW, LEGENDARY_DRAW = 0.1, 0.7, 0.9, 0.97, 0.999
BETTER, OTHER = 0.0, 0.9  # the parent draw
KEEPS, LOSES = 0.0, 0.9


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


def _changed(values, **talent):
    record = ProgressionSettingsDefinition(**{**values, "birth_talent": {**values["birth_talent"], **talent}})
    return progression_settings(SimpleNamespace(progression_settings={PROGRESSION_SETTINGS_ID: record}))


def _gift(rank):
    return None if rank is None else BirthGift(rank)


def test_the_data_holds_the_five_ranks_and_the_family_numbers(settings):
    talent = settings.birth_talent
    assert [(r.name, r.odds, r.extra_points) for r in talent.ranks] == [("common", 600, 0), ("promising", 250, 1), ("gifted", 110, 2), ("excellent", 35, 3), ("legendary", 5, 5)]
    assert (talent.takes_after_better, talent.keeps_rank, talent.highest_handed_on) == (0.7, 0.5, "excellent")


@pytest.mark.parametrize("draw, rank", [
    (0.0, "common"), (0.5999, "common"), (0.6, "promising"), (0.8499, "promising"), (0.85, "gifted"), (0.96, "excellent"), (0.995, "legendary"), (0.9999, "legendary"),
])
def test_a_draw_falls_on_a_rank_by_the_odds(settings, draw, rank):
    assert rank_of_draw(draw, settings.birth_talent) == rank


def test_20000_bodies_fall_on_the_ranks_as_the_odds_say(settings):
    counts = Counter(own_gift(42, body_id, "human", settings).rank for body_id in range(1, 20001))
    for rank, expected, within in (("common", 12000, 3000), ("promising", 5000, 1250), ("gifted", 2200, 550), ("excellent", 700, 175), ("legendary", 100, 50)):
        assert abs(counts[rank] - expected) <= within, (rank, counts[rank])


@pytest.mark.parametrize("mother, father, own, parent, keep, rank", [
    ("gifted", "common", COMMON_DRAW, BETTER, KEEPS, "gifted"),
    ("common", "gifted", COMMON_DRAW, BETTER, KEEPS, "gifted"),  # the better parent, whichever it is
    ("gifted", "common", COMMON_DRAW, OTHER, KEEPS, "common"),
    ("gifted", "promising", COMMON_DRAW, OTHER, KEEPS, "promising"),
    ("gifted", "common", COMMON_DRAW, BETTER, LOSES, "promising"),
    ("gifted", "common", COMMON_DRAW, 0.7, KEEPS, "common"),  # a draw at takes_after_better is the other parent
    ("gifted", "common", COMMON_DRAW, BETTER, 0.5, "promising"),  # a draw at keeps_rank loses one
    ("legendary", "common", COMMON_DRAW, BETTER, KEEPS, "excellent"),  # legendary hands on at most excellent
    ("legendary", "common", COMMON_DRAW, BETTER, LOSES, "gifted"),  # capped first, then one less
    ("legendary", "legendary", LEGENDARY_DRAW, BETTER, KEEPS, "legendary"),  # rolled, not handed on
    ("common", "common", EXCELLENT_DRAW, BETTER, KEEPS, "excellent"),  # a lucky own roll
    ("common", "common", COMMON_DRAW, OTHER, LOSES, "common"),  # the lowest does not fall further
    ("excellent", "excellent", PROMISING_DRAW, BETTER, KEEPS, "excellent"),
    ("promising", "promising", GIFTED_DRAW, BETTER, KEEPS, "gifted"),
    (None, None, COMMON_DRAW, BETTER, KEEPS, "common"),  # no gift reads as the lowest
    (None, "gifted", COMMON_DRAW, BETTER, KEEPS, "gifted"),
])
def test_the_family_rule_on_hand_picked_draws(settings, mother, father, own, parent, keep, rank):
    assert gift_from_family(_gift(mother), _gift(father), (own, parent, keep), settings.birth_talent) == BirthGift(rank)


def test_the_draws_are_the_bodys_own_at_tick_0_and_sub_ids_from_4096(settings, monkeypatch):
    asked = []

    def spy(self, domain, tick, entity_id, sub_id=0):
        asked.append((self.seed, domain, tick, entity_id, sub_id))
        return 0.0

    monkeypatch.setattr(DeterministicRNG, "get_float", spy)
    own_gift(7, 12, "human", settings)
    child_gift((BirthGift("gifted"), None), 7, 31, "human", settings)
    appears = (7680, 8448, 9216, 9984)  # 256 x 3n for the trait rows' draw numbers 10 to 13
    assert asked == [(7, Domain.PROGRESSION, 0, body_id, sub_id) for body_id, sub_ids in ((12, (4096, *appears)), (31, (4096, 4352, 4608, *appears))) for sub_id in sub_ids]


def test_the_brothers_of_a_litter_differ(settings):
    litters = [{child_gift((None, None), 42, first + n, "human", settings).rank for n in range(3)} for first in range(100, 400, 3)]
    assert sum(1 for ranks in litters if len(ranks) > 1) > len(litters) / 2


def test_a_neighbouring_seed_does_not_hand_the_same_ranks_round_in_pairs(settings):
    first = [own_gift(42, body_id, "human", settings).rank for body_id in range(1, 201)]
    second = [own_gift(43, body_id, "human", settings).rank for body_id in range(1, 201)]
    assert second != first
    for offset in (0, 1):
        swapped = list(first)
        for at in range(offset, len(swapped) - 1, 2):
            swapped[at], swapped[at + 1] = swapped[at + 1], swapped[at]
        assert second != swapped


def test_a_body_is_given_a_gift_once():
    body = V2EntityBuilder(3).kind("human").build()
    assert with_birth_gift(body, None) is body
    born = with_birth_gift(body, BirthGift("gifted"))
    assert born.lifecycle.birth_gift == BirthGift("gifted") and body.lifecycle.birth_gift is None
    assert with_birth_gift(born, BirthGift("gifted")) is born
    assert with_birth_gift(born, BirthGift("legendary")) is born


def test_each_rank_adds_its_points_and_an_unknown_rank_is_refused(settings):
    assert [extra_points(_gift(rank), settings) for rank in (None, "common", "promising", "gifted", "excellent", "legendary")] == [0, 0, 1, 2, 3, 5]
    with pytest.raises(UnknownBirthRankError, match="'mythic'"):
        extra_points(BirthGift("mythic"), settings)


def test_the_potential_of_a_human_and_a_troll(catalog, settings):
    human, troll = catalog.species["human"], catalog.species["troll"]
    assert potential(human, None, settings) == 100
    assert potential(human, BirthGift("gifted"), settings) == 117
    assert potential(troll, BirthGift("common"), settings) == 125


def test_a_sixth_rank_is_a_row_of_data(values):
    rows = [*values["birth_talent"]["ranks"], {"name": "mythic", "odds": 0, "extra_points": 8}]
    only_new = [{**row, "odds": 1 if row["name"] == "mythic" else 0} for row in rows]
    rolled = _changed(values, ranks=only_new)
    assert own_gift(42, 1, "human", rolled).rank == "mythic"
    assert extra_points(BirthGift("mythic"), rolled) == 8
    handed = _changed(values, ranks=rows, highest_handed_on="mythic")
    assert gift_from_family(BirthGift("mythic"), None, (COMMON_DRAW, BETTER, KEEPS), handed.birth_talent) == BirthGift("mythic")


def _rows(values, at, **change):
    rows = [dict(row) for row in values["birth_talent"]["ranks"]]
    rows[at].update(change)
    return rows


@pytest.mark.parametrize("at, change, names", [
    (1, {"name": "common"}, "two rows of one name.*common"),
    (0, {"extra_points": 1}, "first rank 'common'"),
    (2, {"extra_points": 1}, "rank 'gifted'"),  # not above promising's 1
    (3, {"extra_points": 0}, "rank 'excellent'"),
    (2, {"odds": -1}, "ranks.2.odds"),
])
def test_a_bad_rank_row_is_refused_and_named(values, at, change, names):
    with pytest.raises(ValidationError, match=names):
        _changed(values, ranks=_rows(values, at, **change))


@pytest.mark.parametrize("talent, names", [
    ({"highest_handed_on": "mythic"}, "highest_handed_on 'mythic'"),
    ({"takes_after_better": 1.5}, "takes_after_better"),
    ({"keeps_rank": -0.1}, "keeps_rank"),
    ({"ranks": []}, "ranks"),
])
def test_a_bad_family_number_is_refused_and_named(values, talent, names):
    with pytest.raises(ValidationError, match=names):
        _changed(values, **talent)


def test_ranks_without_any_odds_are_refused(values):
    with pytest.raises(ValidationError, match="no rank has odds above 0"):
        _changed(values, ranks=[{**row, "odds": 0} for row in values["birth_talent"]["ranks"]])


def test_the_block_is_required(values):
    with pytest.raises(ValidationError, match="birth_talent"):
        ProgressionSettingsDefinition(**{k: v for k, v in values.items() if k != "birth_talent"})
