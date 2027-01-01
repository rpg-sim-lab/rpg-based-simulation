"""One fight's factor sum is capped (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL; rpg-designer design read b8f5a1b4, shape B).

fight XP = fight_xp_base x min(sum of the counted opponents' factors, fight_xp_max_factor_sum), rounded half up once; a null cap is today's uncapped formula
(the exact revert). The kill bonus has no cap. XpGrant.factor_sum_cap carries the cap so the amount recomputes from the terms. Values are read from the
settings under test, so these tests hold at any data values.
"""
from __future__ import annotations

import dataclasses

import pytest
from pydantic import ValidationError

from src.content.progression_settings import PROGRESSION_SETTINGS_ID, progression_settings
from src.content.repository import CatalogRepository
from src.content.settings_schema import ProgressionSettingsDefinition
from src.core.builder import V2EntityBuilder
from src.core.fight import FightOpponent, FightRecord
from src.progression.combat_xp import FIGHT, KILL, _round_grant, fight_xp, grant_total, kill_xp


@pytest.fixture(scope="module")
def s():
    return progression_settings()


def _with(s, **change):
    return dataclasses.replace(s, **change)


def _record(*opponents, own_level=1, own_band="small"):
    return FightRecord(started_tick=90, last_blow_tick=100, opponents=tuple(opponents), own_level=own_level, own_band=own_band)


def _uncapped(record, s):
    counted = tuple(record.opponents)[: s.fight_xp_max_opponents]
    lf = lambda o: max(s.level_factor_min, min(s.level_factor_max, max(1, o.level) / max(1, record.own_level)))  # noqa: E731
    bf = lambda o: 1.0 if o.band is None or record.own_band is None else max(s.band_factor_min, min(s.band_factor_max, s.band_weight[o.band] / s.band_weight[record.own_band]))  # noqa: E731
    return _round_grant(sum(s.fight_xp_base * lf(o) * bf(o) for o in counted))


BRAWL = (FightOpponent(7, 1, "small"), FightOpponent(8, 1, "large"), FightOpponent(9, 3, "large"))   # factors 1 + 2.25 + 6.75 = 10.0


def test_a_sum_above_the_cap_pays_base_times_the_cap(s):
    s = _with(s, fight_xp_base=40, fight_xp_max_factor_sum=1.5)
    grant = fight_xp(_record(*BRAWL), s)
    assert grant.kind == FIGHT and grant.amount == 60 and len(grant.terms) == 3   # 40 x min(10.0, 1.5); every opponent stays in the trace


def test_a_sum_below_the_cap_pays_the_sum(s):
    s = _with(s, fight_xp_base=40, fight_xp_max_factor_sum=1.5)
    assert fight_xp(_record(FightOpponent(7, 1, "small")), s).amount == 40       # 40 x min(1.0, 1.5)


def test_a_null_cap_is_the_uncapped_formula(s):
    s = _with(s, fight_xp_max_factor_sum=None)
    for opponents in (BRAWL, BRAWL[:1], BRAWL[1:2]):
        grant = fight_xp(_record(*opponents), s)
        assert grant.amount == _uncapped(_record(*opponents), s) and grant.factor_sum_cap is None


def test_a_cap_at_the_largest_possible_sum_equals_no_cap(s):
    largest = s.fight_xp_max_opponents * s.level_factor_max * s.band_factor_max     # 3 x 3.0 x 3.0 = 27.0 at the current clamps
    strongest = tuple(FightOpponent(10 + i, 9, "large") for i in range(s.fight_xp_max_opponents))
    record = _record(*strongest, own_level=1, own_band="small")
    assert fight_xp(record, _with(s, fight_xp_max_factor_sum=largest)).amount == fight_xp(record, _with(s, fight_xp_max_factor_sum=None)).amount


def test_a_fight_grant_carries_the_cap_and_a_kill_grant_does_not(s):
    s = _with(s, fight_xp_max_factor_sum=1.25)
    assert fight_xp(_record(*BRAWL), s).factor_sum_cap == 1.25
    killer = V2EntityBuilder(1).kind("goblin").identity(evolution_level=1).location(1.0, 1.0).build()
    victim = V2EntityBuilder(2).kind("orc").identity(evolution_level=9).location(1.0, 1.0).build()
    grant = kill_xp(killer, victim, s)
    assert grant.kind == KILL and grant.factor_sum_cap is None


def test_the_kill_bonus_is_never_capped(s):
    s = _with(s, kill_xp_bonus=8, fight_xp_max_factor_sum=1.0)
    killer = V2EntityBuilder(1).kind("goblin").identity(evolution_level=1).location(1.0, 1.0).build()
    victim = V2EntityBuilder(2).kind("orc").identity(evolution_level=9).location(1.0, 1.0).build()   # level 3.0 x band large/small 2.25
    assert kill_xp(killer, victim, s).amount == _round_grant(8 * s.level_factor_max * min(s.band_factor_max, s.band_weight["large"] / s.band_weight["small"]))


@pytest.mark.parametrize("cap", [None, 1.0, 1.25, 1.5, 27.0])
def test_every_grant_recomputes_from_its_terms_and_cap(s, cap):
    s = _with(s, fight_xp_max_factor_sum=cap)
    for opponents in (BRAWL, BRAWL[:1], BRAWL[1:]):
        grant = fight_xp(_record(*opponents), s)
        total = sum(t.base * t.level_factor * t.band_factor for t in grant.terms)
        expected = total if grant.factor_sum_cap is None else min(total, grant.factor_sum_cap * grant.terms[0].base)
        assert grant.amount == _round_grant(expected) == _round_grant(grant_total(grant.terms, grant.factor_sum_cap))


def test_a_capped_total_rounds_half_up_and_pays_at_least_1(s):
    assert fight_xp(_record(*BRAWL), _with(s, fight_xp_base=5, fight_xp_max_factor_sum=1.5)).amount == 8      # 5 x 1.5 = 7.5 -> 8
    assert fight_xp(_record(*BRAWL), _with(s, fight_xp_base=1, fight_xp_max_factor_sum=0.25)).amount == 1     # 0.25 -> at least 1
    assert fight_xp(_record(*BRAWL), _with(s, fight_xp_base=0, fight_xp_max_factor_sum=1.5)).amount == 0      # a base of 0 pays 0


# --- the data and the schema ---------------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def values():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo.progression_settings[PROGRESSION_SETTINGS_ID].model_dump()


def test_the_cap_is_read_from_data(s, values):
    assert s.fight_xp_max_factor_sum == values["fight_xp_max_factor_sum"]


def test_the_cap_key_is_required(values):
    missing = {k: v for k, v in values.items() if k != "fight_xp_max_factor_sum"}
    with pytest.raises(ValidationError):
        ProgressionSettingsDefinition(**missing)


@pytest.mark.parametrize("bad", [0.0, -1.5])
def test_a_cap_at_or_below_0_is_refused(values, bad):
    with pytest.raises(ValidationError):
        ProgressionSettingsDefinition(**{**values, "fight_xp_max_factor_sum": bad})


def test_a_null_cap_loads_as_none(values):
    assert ProgressionSettingsDefinition(**{**values, "fight_xp_max_factor_sum": None}).fight_xp_max_factor_sum is None
