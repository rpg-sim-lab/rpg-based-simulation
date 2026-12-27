"""The recover goal's lines: the stamina lines are a one-record catalog family (data/content/strategy/recover_settings.yaml), the health lines are the injured body state's, and the two
predicates read them strictly."""
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.content.body_states import recovered_health_share, wounded_health_share
from src.content.recover_settings import (
    RecoverSettings,
    RecoverSettingsError,
    is_recovered,
    recover_settings,
    recovery_starts,
)
from src.content.repository import CatalogRepository
from tests.unit.engine.lodging_kernel import hero

REAL = Path("data/content")
FILE = "strategy/recover_settings.yaml"


def _content_with(tmp_path, name="c", **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / "strategy" / "recover_settings.yaml"
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def _body(hp: int, stamina: float, max_stamina: float = 100.0):
    subject = hero(1, (5.0, 5.0), debt=0.0, project=False)
    return replace(subject, combat=replace(subject.combat, hp=hp, max_hp=100), stamina=replace(subject.stamina, current=stamina, max_stamina=max_stamina))


def test_the_shipped_lines() -> None:
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    assert recover_settings(repo) == RecoverSettings(stamina_start=0.50, stamina_end=0.90, health_weight=80.0, stamina_weight=40.0)
    assert (wounded_health_share(repo), recovered_health_share(repo)) == (0.70, 0.80)


@pytest.mark.parametrize(("hp", "stamina", "starts"), [(69, 100.0, True), (70, 100.0, False), (100, 49.0, True), (100, 50.0, False)])
def test_recovery_starts_strictly_below_a_start_line(hp: int, stamina: float, starts: bool) -> None:
    assert recovery_starts(_body(hp, stamina)) is starts


@pytest.mark.parametrize(("hp", "stamina", "done"), [(80, 90.0, True), (79, 100.0, False), (100, 89.0, False)])
def test_a_body_is_recovered_at_both_end_lines(hp: int, stamina: float, done: bool) -> None:
    assert is_recovered(_body(hp, stamina)) is done


def test_a_body_with_no_stamina_pool_counts_as_full() -> None:
    body = _body(80, 0.0, max_stamina=0.0)
    assert is_recovered(body) and not recovery_starts(body)


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path) -> None:
    base, _ = _load(_content_with(tmp_path, "base"))
    other, _ = _load(_content_with(tmp_path, "other", stamina_end=0.95))
    assert base.fingerprint != other.fingerprint and recover_settings(other).stamina_end == 0.95


@pytest.mark.parametrize("key", ["health_weight", "stamina_weight"])
def test_a_weight_is_part_of_the_catalog_fingerprint(tmp_path, key: str) -> None:
    base, _ = _load(_content_with(tmp_path, "base"))
    other, _ = _load(_content_with(tmp_path, "other", **{key: 55.0}))
    assert base.fingerprint != other.fingerprint and getattr(recover_settings(other), key) == 55.0


def test_a_catalog_without_the_record_is_a_typed_error_not_a_default(tmp_path) -> None:
    root = _content_with(tmp_path)
    (root / "strategy" / "recover_settings.yaml").unlink()
    repo, _ = _load(root)
    with pytest.raises(RecoverSettingsError, match="no record"):
        recover_settings(repo)
