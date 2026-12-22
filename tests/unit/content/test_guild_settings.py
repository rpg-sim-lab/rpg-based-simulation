"""Item 8 JOIN (ORG-05): the join's tuning values are a one-record catalog family, not code constants."""
from types import SimpleNamespace

import pytest

from src.content.common_knowledge_seed import warmed_catalog
from src.content.guild_affinity import GuildSettingsError, guild_settings
from src.content.schema import GuildSettingsDefinition


def test_the_shipped_values_equal_the_constants_they_replaced():
    values = guild_settings(warmed_catalog())
    assert (values.join_utility, values.join_reach) == (25.0, 1.0)


def test_a_catalog_with_no_record_is_refused_by_name():
    with pytest.raises(GuildSettingsError, match=r"strategy/guild_settings\.yaml"):
        guild_settings(SimpleNamespace(guild_settings={}))


@pytest.mark.parametrize("bad", [{"join_utility": 0.0, "join_reach": 1.0}, {"join_utility": 25.0, "join_reach": -1.0}, {"join_utility": 25.0}])
def test_a_bad_or_missing_value_is_refused_by_the_schema(bad):
    with pytest.raises(ValueError):
        GuildSettingsDefinition(id="guild_settings", **bad)
