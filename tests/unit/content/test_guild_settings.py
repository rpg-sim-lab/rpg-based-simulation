"""Item 8 JOIN (ORG-05): the guild goals' tuning values are a one-record catalog family, not code constants, and the join is above a quest's base bid."""
from copy import copy
from types import SimpleNamespace

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_affinity import GuildSettingsError, guild_settings
from src.content.guild_schema import GuildSettingsDefinition
from src.engine import behavior_consumers
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    get_catalog,
    get_perception_gate,
    get_pressure_resolver,
    reset_behavior_consumers,
)


def test_the_shipped_values():
    values = guild_settings(warmed_catalog())
    assert (values.join_utility, values.join_reach) == (31.0, 1.0)
    assert (values.quest_bid_base, values.quest_bid_per_value, values.quest_bid_cap, values.quest_bid_penalty) == (25.0, 15.0, 40.0, 20.0)
    assert (values.quest_reserve_meals, values.quest_far_tiles, values.quest_far_weight, values.quest_risk_weight, values.quest_expiry_ticks) == (4, 60.0, 0.2, 0.6, 4800)


def test_a_catalog_with_no_record_is_refused_by_name():
    with pytest.raises(GuildSettingsError, match=r"strategy/guild_settings\.yaml"):
        guild_settings(SimpleNamespace(guild_settings={}))


def _values(**changed):
    """A whole valid record with `changed` applied."""
    values = {"join_utility": 31.0, "join_reach": 1.0, "quest_bid_base": 25.0, "quest_bid_per_value": 15.0, "quest_bid_cap": 40.0,
              "quest_bid_penalty": 20.0, "quest_reserve_meals": 4, "quest_far_tiles": 60.0, "quest_far_weight": 0.2, "quest_risk_weight": 0.6, "quest_expiry_ticks": 4800, "quest_reward_xp": 33, "quest_hold_max": 1,
              "explore_min_distance": 15.0, "explore_max_distance": 40.0, "explore_target_snap_tiles": 3, "quest_pressure_weight_scale": 2.0}
    return {**values, **changed}


@pytest.mark.parametrize("bad", [{"join_utility": 0.0}, {"quest_bid_base": 0.0}, {"quest_expiry_ticks": 0}, {"join_reach": -1.0}, {"quest_hold_max": 0}, {"quest_reward_xp": -1}])
def test_a_bad_value_is_refused_by_the_schema(bad):
    with pytest.raises(ValueError):
        GuildSettingsDefinition(id="guild_settings", **_values(**bad))


@pytest.mark.parametrize("missing", ["join_reach", "quest_bid_base", "quest_reward_xp"])
def test_a_missing_value_is_refused_by_the_schema(missing):
    with pytest.raises(ValueError):
        GuildSettingsDefinition(id="guild_settings", **{k: v for k, v in _values().items() if k != missing})


def _catalog_with(join: float, base: float):
    """The shipped catalog with another pair of utilities in its guild record."""
    catalog = copy(warmed_catalog())
    catalog.guild_settings = {"guild_settings": GuildSettingsDefinition(id="guild_settings", **_values(join_utility=join, quest_bid_base=base))}
    return catalog


@pytest.mark.parametrize("join", [25.0, 24.0])
def test_a_join_that_is_not_above_the_quest_bid_base_is_refused_naming_the_file_and_both_values(join):
    with pytest.raises(GuildSettingsError, match=rf"strategy/guild_settings\.yaml: join_utility {join} must be above quest_bid_base 25\.0"):
        guild_settings(_catalog_with(join, 25.0))


def test_the_check_runs_when_a_catalog_is_installed():
    """At the install, not at the first score. The kernel's content warmup installs its catalog through this call; what a kernel does after a refusal is in tests/integration/content/test_kernel_with_a_refused_catalog.py."""
    bad, good = _catalog_with(25.0, 25.0), _catalog_with(31.0, 25.0)
    try:
        with pytest.raises(GuildSettingsError, match="must be above quest_bid_base"):
            configure_behavior_consumers(bad)
        configure_behavior_consumers(good)
    finally:
        reset_behavior_consumers()


def test_a_refused_catalog_leaves_the_installed_one_in_place():
    good = _catalog_with(31.0, 25.0)
    try:
        configure_behavior_consumers(good)
        gate, resolver = get_perception_gate(), get_pressure_resolver()
        with pytest.raises(GuildSettingsError):
            configure_behavior_consumers(_catalog_with(25.0, 25.0))
        assert get_catalog() is good
        assert get_perception_gate() is gate
        assert get_pressure_resolver() is resolver
    finally:
        reset_behavior_consumers()


def test_a_refused_catalog_is_not_installed_when_none_was():
    bad = _catalog_with(25.0, 25.0)
    reset_behavior_consumers()
    try:
        with pytest.raises(GuildSettingsError):
            configure_behavior_consumers(bad)
        assert (behavior_consumers._catalog, behavior_consumers._perception_gate, behavior_consumers._pressure_resolver) == (None, None, None)
    finally:
        reset_behavior_consumers()


def test_a_refused_default_catalog_is_not_installed(monkeypatch):
    """The lazy load takes the same path: a refusal there leaves nothing installed."""
    bad = _catalog_with(25.0, 25.0)
    bad.load_all = lambda: None
    monkeypatch.setattr("src.content.repository.CatalogRepository", lambda root: bad)
    reset_behavior_consumers()
    try:
        with pytest.raises(GuildSettingsError):
            get_catalog()
        assert behavior_consumers._catalog is None
    finally:
        reset_behavior_consumers()
