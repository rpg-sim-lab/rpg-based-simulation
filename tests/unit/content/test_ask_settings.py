"""The ask settings are a one-record catalog family: validated by the schema and part of the catalog fingerprint."""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.ask_settings import AskSettings, ask_settings
from src.content.repository import CatalogRepository
from src.content.settings_schema import AskSettingsDefinition

REAL = Path("data/content")


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_shipped_catalog_says_one_day():
    repo, report = _load(REAL)

    assert "strategy/ask_settings.yaml" not in report.schema_errors
    assert ask_settings(repo) == AskSettings(wait_days=1, max_entries=64, helpers_per_task=1)


@pytest.mark.parametrize("bad", [0, "1", 1.5])
def test_a_wait_that_is_not_a_positive_integer_is_refused(bad):
    with pytest.raises(ValueError):
        AskSettingsDefinition(id="ask_settings", wait_days=bad, max_entries=64, helpers_per_task=1)


def test_changing_the_wait_changes_the_catalog_fingerprint(tmp_path):
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    before = _load(root)[1].fingerprint
    path = root / "strategy" / "ask_settings.yaml"
    records = yaml.safe_load(path.read_text())
    records[0]["wait_days"] = 2
    path.write_text(yaml.safe_dump(records))

    assert _load(root)[1].fingerprint != before
