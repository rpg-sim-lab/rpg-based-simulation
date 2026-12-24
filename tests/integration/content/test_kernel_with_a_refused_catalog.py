"""A kernel whose content is refused is not built: the error names the file, and nothing of the refused catalog is installed."""
import shutil
import threading

import pytest
import yaml

from src.config.profiles import PROD_SMALL
from src.content import terrain_cost, warmup
from src.content.guild_affinity import GuildSettingsError
from src.content.paths import ContentPathConfig
from src.content.repository import CANONICAL_FAMILIES, CatalogRepository
from src.content.warmup import ContentWarmupService
from src.content_semantics import faction
from src.core.state import AuthoritativeState
from src.engine import behavior_consumers
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

SEED = 42
GUILD = "strategy/guild_settings.yaml"
ENGAGEMENT = "strategy/engagement_settings.yaml"
UNREADABLE = "items: [unclosed\n  - : {"


@pytest.fixture
def content(tmp_path, monkeypatch):
    """A copy of the shipped content that the warmup reads; what is installed now comes back after the test."""
    for module, name in ((behavior_consumers, "_catalog"), (behavior_consumers, "_perception_gate"), (behavior_consumers, "_pressure_resolver"),
                         (faction, "_semantics_service_cache"), (terrain_cost, "_terrain_cache")):
        monkeypatch.setattr(module, name, getattr(module, name))
    root = tmp_path / "content"
    shutil.copytree("data/content", root)
    monkeypatch.setattr(warmup, "ContentPathConfig", lambda: ContentPathConfig(content_root=str(root)))
    return root


def _set(path, **values):
    data = yaml.safe_load(path.read_text())
    (data["items"] if isinstance(data, dict) else data)[0].update(values)
    path.write_text(yaml.safe_dump(data))


def _kernel():
    return Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=SEED), rng=DeterministicRNG(SEED),
                  flags={"no_frame_pacing": True, "no_replay": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _installed():
    return (behavior_consumers._catalog, behavior_consumers._perception_gate, behavior_consumers._pressure_resolver,
            faction._semantics_service_cache, terrain_cost._terrain_cache)


def test_the_shipped_content_builds_a_kernel_that_ticks(content):
    kernel = _kernel()
    try:
        kernel.tick_once()
        assert behavior_consumers.get_catalog().content_dir == str(content)
    finally:
        kernel.shutdown()


def test_a_guild_join_level_with_the_visit_stops_the_kernel_with_its_own_error(content):
    _set(content / GUILD, join_utility=25.0, visit_utility=25.0)
    with pytest.raises(GuildSettingsError, match="guild_settings.yaml.*must be above visit_utility"):
        _kernel()


def test_a_too_short_engagement_hold_stops_the_kernel(content):
    _set(content / ENGAGEMENT, engagement_hold_ticks=1)
    with pytest.raises(ValueError, match="engagement_hold_ticks"):
        _kernel()


def test_a_field_the_schema_rejects_stops_the_kernel_naming_file_and_field(content):
    _set(content / GUILD, join_reach=-1.0)
    with pytest.raises(ValueError, match=r"(?s)guild_settings\.yaml.*join_reach"):
        _kernel()


def test_an_unreadable_item_file_stops_the_kernel_and_no_item_table_in_code_stands_in(content):
    (content / "world/items.yaml").write_text(UNREADABLE)
    with pytest.raises(ValueError, match="world/items.yaml"):
        _kernel()


def test_a_missing_required_file_stops_the_kernel(content):
    (content / "world/items.yaml").unlink()
    with pytest.raises(ValueError, match="world/items.yaml"):
        _kernel()


@pytest.mark.parametrize("path", [spec.path for spec in CANONICAL_FAMILIES])
def test_an_unreadable_file_of_any_family_is_refused_by_name(content, path):
    (content / path).write_text(UNREADABLE)
    with pytest.raises(ValueError, match=path):
        ContentWarmupService.warmup()


@pytest.mark.parametrize("installed_before", [True, False])
def test_a_refused_catalog_reaches_no_consumer_and_starts_no_thread(content, installed_before):
    ContentWarmupService.reset()
    if installed_before:
        good = CatalogRepository(str(content))
        good.load_all()
        ContentWarmupService.warmup(good)
    before, threads = _installed(), set(threading.enumerate())
    _set(content / GUILD, join_utility=25.0, visit_utility=25.0)
    with pytest.raises(GuildSettingsError):
        _kernel()
    assert all(now is then for now, then in zip(_installed(), before, strict=True))
    assert set(threading.enumerate()) <= threads
