"""Item 8 JOIN (ORG-05): the guild goals' tuning values are a one-record catalog family, not code constants, and the join is above the visit."""
from copy import copy
from types import SimpleNamespace

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_affinity import GuildSettingsError, guild_settings
from src.content.schema import GuildSettingsDefinition
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)


def test_the_shipped_values_equal_the_constants_they_replaced():
    values = guild_settings(warmed_catalog())
    assert (values.join_utility, values.visit_utility, values.join_reach) == (26.0, 25.0, 1.0)


def test_a_catalog_with_no_record_is_refused_by_name():
    with pytest.raises(GuildSettingsError, match=r"strategy/guild_settings\.yaml"):
        guild_settings(SimpleNamespace(guild_settings={}))


@pytest.mark.parametrize("bad", [
    {"join_utility": 0.0, "visit_utility": 25.0, "join_reach": 1.0},
    {"join_utility": 26.0, "visit_utility": 0.0, "join_reach": 1.0},
    {"join_utility": 26.0, "visit_utility": 25.0, "join_reach": -1.0},
    {"join_utility": 26.0, "visit_utility": 25.0},
    {"join_utility": 26.0, "join_reach": 1.0},
])
def test_a_bad_or_missing_value_is_refused_by_the_schema(bad):
    with pytest.raises(ValueError):
        GuildSettingsDefinition(id="guild_settings", **bad)


def _catalog_with(join: float, visit: float):
    """The shipped catalog with another pair of utilities in its guild record."""
    catalog = copy(warmed_catalog())
    catalog.guild_settings = {"guild_settings": GuildSettingsDefinition(id="guild_settings", join_utility=join, visit_utility=visit, join_reach=1.0)}
    return catalog


@pytest.mark.parametrize("join", [25.0, 24.0])
def test_a_join_that_is_not_above_the_visit_is_refused_naming_the_file_and_both_values(join):
    with pytest.raises(GuildSettingsError, match=rf"strategy/guild_settings\.yaml: join_utility {join} must be above visit_utility 25\.0"):
        guild_settings(_catalog_with(join, 25.0))


def test_the_check_runs_when_a_catalog_is_installed():
    """Before the first tick, not at the first score: the kernel's content warmup installs its catalog through this call."""
    bad, good = _catalog_with(25.0, 25.0), _catalog_with(26.0, 25.0)
    try:
        with pytest.raises(GuildSettingsError, match="must be above visit_utility"):
            configure_behavior_consumers(bad)
        configure_behavior_consumers(good)
    finally:
        reset_behavior_consumers()
