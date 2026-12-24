"""What a kernel does today when its content is refused at the install, here a guild join that is not above the visit.

This pins the present behaviour, not a wish: TCK-20261224-A-REFUSED-CATALOG-LETS-THE-KERNEL-START-AND-FAIL-AT-ITS-FIRST-TICK
asks whether such a kernel should stop when it is built, and its ruling may change what is right here.
"""
import logging

import pytest

from src.config.profiles import PROD_SMALL
from src.content import terrain_cost
from src.content.repository import CatalogRepository, ContentHotPathViolation
from src.content.schema import GuildSettingsDefinition
from src.content_semantics import faction
from src.engine import behavior_consumers
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world

SEED = 42
INSTALLED = ("_catalog", "_perception_gate", "_pressure_resolver")


@pytest.fixture
def state():
    return compile_world("crowded_frontier", SEED)


@pytest.fixture
def refused_content(state, monkeypatch):
    """Every catalog loaded from here on has the join on the visit's value. What is installed now comes back after the test."""
    for name in INSTALLED:
        monkeypatch.setattr(behavior_consumers, name, getattr(behavior_consumers, name))
    monkeypatch.setattr(faction, "_semantics_service_cache", faction._semantics_service_cache)
    monkeypatch.setattr(terrain_cost, "_terrain_cache", terrain_cost._terrain_cache)
    load_all = CatalogRepository.load_all

    def load_with_a_tie(self, *args, **kwargs):
        result = load_all(self, *args, **kwargs)
        self.guild_settings = {"guild_settings": GuildSettingsDefinition(id="guild_settings", join_utility=25.0, visit_utility=25.0, join_reach=1.0)}
        return result

    good = CatalogRepository("data/content")
    good.load_all()
    monkeypatch.setattr(CatalogRepository, "load_all", load_with_a_tie)
    return good


def _kernel(state):
    return Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True, "no_replay": True},
                  executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())


def _refusal_logged(caplog):
    return any(r.levelno == logging.WARNING and "must be above visit_utility" in r.getMessage() for r in caplog.records)


def test_with_no_catalog_installed_the_kernel_is_built_and_its_first_tick_raises(state, refused_content, caplog):
    behavior_consumers.reset_behavior_consumers()
    kernel = _kernel(state)
    try:
        assert _refusal_logged(caplog)
        with pytest.raises(ContentHotPathViolation):
            kernel.tick_once()
    finally:
        kernel.shutdown()


def test_with_a_catalog_installed_the_ticks_go_on_with_the_old_one(state, refused_content, caplog):
    behavior_consumers.configure_behavior_consumers(refused_content)
    kernel = _kernel(state)
    try:
        assert _refusal_logged(caplog)
        for _ in range(3):
            kernel.tick_once()
        assert behavior_consumers.get_catalog() is refused_content
    finally:
        kernel.shutdown()
