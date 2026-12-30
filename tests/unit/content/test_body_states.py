"""The body states are a catalog family (data/content/combat/body_states.yaml): schema-validated, part of the catalog fingerprint, and the one source of "wounded"."""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.body_states import BodyStateRow, BodyStatesError, body_state_rows, wounded_health_share
from src.content.repository import CatalogRepository

REAL = Path("data/content")
FILE = "combat/body_states.yaml"


def _content_with(tmp_path, name, *, duplicate=False, **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    if duplicate:
        records.append(dict(records[0]))
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_shipped_row_loads_without_a_schema_error():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    assert body_state_rows(repo) == (BodyStateRow("injured", "health_share", "below", 0.7, 0.8, 1.4, False),
                                     BodyStateRow("out_of_breath", "stamina_points", "below", 10.0, 30.0, 1.4, True))
    assert wounded_health_share(repo) == 0.7


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    shipped, _ = _load(REAL)
    changed, _ = _load(_content_with(tmp_path, "c", enter=0.6))
    assert wounded_health_share(changed) == 0.6
    assert changed.fingerprint != shipped.fingerprint


@pytest.mark.parametrize("values", [{"measure": "luck"}, {"worse_when": "sideways"}, {"enter": 0.9, "leave": 0.5}, {"worse_when": "above"},
                                    {"enter": -0.1}, {"leave": 1.1}, {"pace": 0.9}])
def test_a_bad_row_is_refused_and_there_is_no_silent_default(tmp_path, values):
    repo, report = _load(_content_with(tmp_path, "bad", **values))
    assert FILE in report.schema_errors
    with pytest.raises(BodyStatesError, match="body_states.yaml"):  # the other rows still load
        wounded_health_share(repo)


def test_a_second_row_with_the_same_id_is_reported(tmp_path):
    _, report = _load(_content_with(tmp_path, "twice", duplicate=True))
    assert "injured" in report.duplicate_ids
