"""The running API serves the quality hub of its kernel's SimQ observer."""
from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.dependencies import get_engine_manager, get_quality_hub
from src.api.server import create_v2_app
from src.config.profiles import PROD_SMALL
from src.simulation_quality.wiring import quality_hub_of


def test_the_api_serves_the_hub_of_the_kernel_observer(monkeypatch):
    monkeypatch.setenv("QUALITY_FEED_MODE", "inprocess")
    monkeypatch.delenv("QUALITY_SCORING_DISABLED", raising=False)
    app = create_v2_app(PROD_SMALL, seed=42, world_id="sandbox_world")
    with TestClient(app):
        hub = get_quality_hub()
        assert hub is not None
        assert hub is quality_hub_of(get_engine_manager().kernel.run_observers)
