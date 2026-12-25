"""A Kernel built in a unit test leaves the real data/runs untouched: the root conftest redirects the repository's default base to tmp_path for a mocked rng or a default run id."""
from __future__ import annotations

import os
from unittest.mock import MagicMock

import pytest

from src.config.profiles import PROD_SMALL
from src.core.state import AuthoritativeState
from src.engine.kernel import Kernel
from tests.named_run_dirs import remove_run_dir

REAL_RUNS = os.path.abspath("data/runs")


def _private_cwd(tmp_path, monkeypatch):
    """A cwd with its own empty ``data/runs``. The kernel loads ``data/content`` relative to the cwd into process-wide singletons, so every other
    ``data/`` entry is linked in. Other xdist workers write the real ``data/runs`` at the same time, so it cannot be compared before and after."""
    (tmp_path / "data").mkdir()
    for entry in os.listdir("data"):
        if entry != "runs":
            (tmp_path / "data" / entry).symlink_to(os.path.abspath(os.path.join("data", entry)))
    monkeypatch.chdir(tmp_path)


def test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs(tmp_path, monkeypatch):
    _private_cwd(tmp_path, monkeypatch)
    kernel = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=1), rng=MagicMock(), flags={"no_replay": True})
    try:
        assert not os.path.abspath(kernel._artifact_repo.base_dir).startswith(REAL_RUNS)
        assert os.path.isdir(os.path.join(kernel._artifact_repo.base_dir, kernel._run_id))
        assert "Mock" not in kernel._run_id
    finally:
        kernel.shutdown()
    assert not (tmp_path / "data" / "runs").exists()  # a write to the default, relative ``data/runs`` lands here
    assert not os.path.exists(os.path.join(REAL_RUNS, kernel._run_id))


def test_a_kernel_on_a_real_rng_keeps_the_real_default_base(tmp_path):
    from src.platform.rng import DeterministicRNG
    kernel = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=1), rng=DeterministicRNG(1), flags={"no_replay": True}, run_id=f"keeps_default_base_{os.getpid()}")
    try:
        assert os.path.abspath(kernel._artifact_repo.base_dir) == REAL_RUNS
    finally:
        kernel.shutdown()
        import shutil
        shutil.rmtree(os.path.join(REAL_RUNS, kernel._run_id), ignore_errors=True)


def test_a_repository_that_names_its_own_base_dir_keeps_it(tmp_path):
    from src.observability.reporting.artifact_repository import RunArtifactRepository
    assert RunArtifactRepository(str(tmp_path / "mine")).base_dir == str(tmp_path / "mine")


@pytest.mark.real_data_runs
def test_a_test_that_opts_out_keeps_the_real_default_base():
    from src.observability.reporting.artifact_repository import RunArtifactRepository
    assert RunArtifactRepository().base_dir == REAL_RUNS


def test_a_default_id_kernel_on_a_real_rng_writes_no_run_folder_into_data_runs(tmp_path, monkeypatch):
    from src.platform.rng import DeterministicRNG
    _private_cwd(tmp_path, monkeypatch)
    kernel = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=1), rng=DeterministicRNG(1), flags={"no_replay": True})
    try:
        assert os.path.isdir(os.path.join(kernel._artifact_repo.base_dir, kernel._run_id))
    finally:
        kernel.shutdown()
    assert not (tmp_path / "data" / "runs").exists()


def test_an_explicit_id_kernel_built_after_a_default_one_keeps_the_real_default_base():
    from src.platform.rng import DeterministicRNG
    run_id = f"explicit_after_default_{os.getpid()}"
    first = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=1), rng=DeterministicRNG(1), flags={"no_replay": True})
    second = Kernel(profile=PROD_SMALL, state=AuthoritativeState(tick=0, seed=1), rng=DeterministicRNG(1), flags={"no_replay": True}, run_id=run_id)
    try:
        assert os.path.abspath(second._artifact_repo.base_dir) == REAL_RUNS
    finally:
        first.shutdown()
        second.shutdown()
        remove_run_dir(run_id)
