"""A copy of the shipped content with one record changed, warmed for the readers of the blow settings and of the attribute table."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Callable

import pytest
import yaml

import src.content.attribute_uses as uses_reader
import src.content.blow_settings as blow_reader
from src.content.repository import CatalogRepository

REAL = Path("data/content")
BLOW_FILE = "combat/blow_settings.yaml"
USES_FILE = "progression/attribute_uses.yaml"


def warm_changed_content(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, file: str, edit: Callable[[Any], None]) -> None:
    """Apply ``edit`` to the first record of ``file`` in a copy of the content and let both readers read that copy."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / file
    records = yaml.safe_load(path.read_text())
    edit(records[0])
    path.write_text(yaml.safe_dump(records))
    catalog = CatalogRepository(str(root))
    catalog.load_all(strict=True)
    monkeypatch.setattr(blow_reader, "warmed_catalog", lambda: catalog)
    monkeypatch.setattr(uses_reader, "warmed_catalog", lambda: catalog)
