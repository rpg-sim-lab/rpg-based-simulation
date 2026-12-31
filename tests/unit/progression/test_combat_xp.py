"""Combat XP grant functions and their data (levelling step 2, TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES).

factor = clamp(opp_level / own_level) x clamp(band_weight[opp] / band_weight[own]); a grant rounds half up once and is at least 1 when its unrounded sum is
above 0 (rpg-planner B1: a base of 0 gives 0). Values: data/content/progression/progression_settings.yaml.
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
from src.progression.combat_xp import FIGHT, KILL, _round_grant, band_factor, fight_xp, kill_xp, level_factor, power_band


@pytest.fixture(scope="module")
def s():
    return progression_settings()


def _body(eid, kind, level=1):
    return V2EntityBuilder(eid).kind(kind).identity(evolution_level=level).location(1.0, 1.0).build()


def test_the_data_holds_the_first_guess_values(s):
    assert (s.fight_xp_base, s.fight_quiet_ticks, s.fight_xp_max_opponents, s.kill_xp_bonus) == (40, 40, 3, 8)   # fight-XP shape values (owner #1045 7407486804; were 25, 40, 3, 50 at levelling step 3, 5, 30, 3, 10 before)
    assert (s.level_factor_min, s.level_factor_max, s.band_factor_min, s.band_factor_max) == (0.25, 3.0, 0.25, 3.0)
    assert dict(s.band_weight) == {"small": 1.0, "medium": 1.5, "large": 2.25}


def test_the_power_band_is_the_kind_s_species_power_and_none_for_a_non_species_kind():
    assert power_band(_body(1, "goblin")) == "small"
    assert power_band(_body(2, "human")) == "medium"
    assert power_band(_body(3, "orc")) == "large"
    assert power_band(_body(4, "not_a_species_kind")) is None


@pytest.mark.parametrize("opp, own, expected", [(1, 1, 1.0), (5, 1, 3.0), (1, 5, 0.25), (2, 1, 2.0), (3, 4, 0.75), (0, 0, 1.0)])
def test_the_level_factor_is_the_clamped_ratio(s, opp, own, expected):
    assert level_factor(opp, own, s) == pytest.approx(expected)


@pytest.mark.parametrize("opp, own, expected", [("large", "small", 2.25), ("small", "large", 1.0 / 2.25), ("medium", "small", 1.5),
                                                ("small", "small", 1.0), (None, "small", 1.0), ("large", None, 1.0)])
def test_the_band_factor_is_the_clamped_weight_ratio_and_1_when_a_band_is_undeclared(s, opp, own, expected):
    assert band_factor(opp, own, s) == pytest.approx(expected)


def test_the_band_factor_respects_its_clamps(s):
    tight = dataclasses.replace(s, band_factor_min=0.5, band_factor_max=2.0)
    assert band_factor("large", "small", tight) == 2.0
    assert band_factor("small", "large", tight) == 0.5


@pytest.mark.parametrize("total, expected", [(22.5, 23), (6.67, 7), (67.5, 68), (2.5, 3), (2.49, 2), (0.1, 1), (0.0, 0), (-1.0, 0)])
def test_a_grant_rounds_half_up_once_with_a_minimum_of_1_only_above_0(total, expected):
    assert _round_grant(total) == expected


@pytest.mark.parametrize("killer, victim, levels, expected", [
    ("goblin", "orc", (1, 1), 18),    # 8 x 1 x 2.25 = 18
    ("goblin", "orc", (1, 5), 54),    # 8 x min(5, 3) x 2.25 = 54
    ("human", "goblin", (1, 1), 5),   # 8 x 1 x 1/1.5 = 5.3 -> 5
    ("human", "human", (1, 1), 8),
    ("orc", "goblin", (5, 1), 1),     # 8 x 0.25 x 0.444 = 0.89 -> 1
])
def test_the_kill_bonus_reads_level_and_power_band(s, killer, victim, levels, expected):
    grant = kill_xp(_body(1, killer, levels[0]), _body(2, victim, levels[1]), s)
    assert grant.kind == KILL and grant.amount == expected
    (term,) = grant.terms
    assert term.opponent_id == 2 and term.base == s.kill_xp_bonus
    assert grant.amount == _round_grant(term.base * term.level_factor * term.band_factor)


def test_a_kill_bonus_of_0_pays_0(s):
    assert kill_xp(_body(1, "goblin"), _body(2, "orc", 5), dataclasses.replace(s, kill_xp_bonus=0)).amount == 0


def _record(*opponents, own_level=1, own_band="small"):
    return FightRecord(opponents=tuple(opponents), started_tick=10, last_blow_tick=20, own_level=own_level, own_band=own_band)


def test_a_fight_grant_sums_each_counted_opponent_and_rounds_once(s):
    record = _record(FightOpponent(7, 1, "small", 3, 0), FightOpponent(8, 1, "large", 0, 4))   # 40 x min(1 + 2.25, 1.5) = 60 (the factor-sum cap)
    grant = fight_xp(record, s)
    assert grant.kind == FIGHT and grant.amount == 60
    assert [t.opponent_id for t in grant.terms] == [7, 8]


def test_only_the_first_max_opponents_count_in_first_blow_order(s):
    record = _record(*(FightOpponent(10 + i, 1, "small") for i in range(5)))
    grant = fight_xp(record, s)
    assert [t.opponent_id for t in grant.terms] == [10, 11, 12] and grant.amount == 60   # 40 x min(3, 1.5)


def test_the_fight_grant_reads_the_record_s_own_snapshot_not_the_body_now(s):
    # S3: own_level/own_band copied at the first blow; nothing else is read.
    low = fight_xp(_record(FightOpponent(7, 2, "small"), own_level=1), s)
    high = fight_xp(_record(FightOpponent(7, 2, "small"), own_level=2), s)
    assert (low.amount, high.amount) == (60, 40)   # 40 x min(2, 1.5); 40 x 1


def test_a_fight_base_of_0_pays_0(s):
    assert fight_xp(_record(FightOpponent(7, 5, "large")), dataclasses.replace(s, fight_xp_base=0)).amount == 0


# --- the schema's validators -------------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def values():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo.progression_settings[PROGRESSION_SETTINGS_ID].model_dump()


@pytest.mark.parametrize("change", [
    {"band_weight": {"small": 1.0, "medium": 1.5}},
    {"band_weight": {"small": 1.0, "medium": 1.5, "large": 2.25, "huge": 3.0}},
    {"band_weight": {"small": 0.0, "medium": 1.5, "large": 2.25}},
    {"level_factor_min": 3.5},
    {"band_factor_min": 3.5},
    {"level_factor_min": 0.0},
    {"fight_quiet_ticks": 0},
    {"fight_xp_max_opponents": 0},
    {"fight_xp_base": -1},
    {"kill_xp_bonus": -1},
])
def test_the_schema_refuses_a_bad_value(values, change):
    with pytest.raises(ValidationError):
        ProgressionSettingsDefinition(**{**values, **change})


def test_the_retired_kill_keys_are_gone(values):
    assert "kill_xp_per_victim_level" not in values and "kill_transfer_xp_per_victim_level" not in values
