"""The review record route (TCK-20261226-THE-SERVER-HANDS-OUT-A-REVIEW-RECORD-WHILE-IT-IS-BEING-WRITTEN): a reader that follows a real kernel gets the
closed file's bytes, in whole lines, and leaves every tick's state hash as it was; each refusal has its own answer; the key and admission limit apply."""
from __future__ import annotations

import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Any, Iterator, List, Tuple

import pytest
from fastapi.testclient import TestClient

import src.api.admission_control as admission_control
from src.api.server import create_v2_app
from src.config.profiles import PROD_SMALL
from src.engine.checkpoint import CanonicalStateHasher
from src.observability.config import ObservabilityConfig, ObservabilityMode
from src.observability.reporting.artifact_repository import RunArtifactRepository
from tools.test_architecture.rpg_gate_run import build_kernel

_KEY = "review-record-route-key"
_AUTH = {"X-API-Key": _KEY}
TICKS = 30


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    admission_control.reset_admission_mode()
    yield
    admission_control.reset_admission_mode()
    ObservabilityConfig.set_override_mode(None)


@pytest.fixture
def client() -> TestClient:
    hashed = hashlib.sha256(_KEY.encode()).hexdigest()
    return TestClient(create_v2_app(PROD_SMALL.model_copy(update={"api_key_hashes": f"reader:{hashed}"})))  # no `with`: no server engine starts


@pytest.fixture
def run_folder() -> Iterator[Tuple[str, Path]]:
    run_id = f"review_route_{uuid.uuid4().hex[:8]}"
    folder = Path(RunArtifactRepository().base_dir) / run_id
    yield run_id, folder
    shutil.rmtree(folder, ignore_errors=True)


def _get(client: TestClient, run_id: str, **params: Any):
    admission_control.reset_admission_mode()  # a test follows faster than the per-key rate allows
    return client.get(f"/api/v1/observability/history/runs/{run_id}/review-record", params=params, headers=_AUTH)


def _take(response, parts: List[bytes]) -> int:
    assert response.status_code == 200, response.text
    assert response.content == b"" or response.content.endswith(b"\n")
    parts.append(response.content)
    return int(response.headers["X-Next-Offset"])


def _run(run_id: str, client: TestClient, follow: bool) -> Tuple[List[str], List[bytes], int]:
    """A pinned kernel run; with ``follow`` a reader asks after every tick, in small pieces, and to the end after shutdown."""
    kernel = build_kernel("frontier_living_world", 42, run_id)
    hashes: List[str] = []
    parts: List[bytes] = []
    offset, open_answers = 0, 0
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            hashes.append(CanonicalStateHasher.get_hash(kernel.state))
            if follow:
                response = _get(client, run_id, offset=offset, max_bytes=2048)
                offset = _take(response, parts)
                assert response.headers["X-Record-State"] == "open"
                open_answers += 1
    finally:
        kernel.shutdown()
    while follow:
        response = _get(client, run_id, offset=offset, max_bytes=2048)
        offset = _take(response, parts)
        if response.headers["X-Record-State"] == "closed" and offset == int(response.headers["X-File-Size"]):
            assert response.headers["X-Close-Reason"] == "shutdown"
            break
        assert response.content, "no progress"
    return hashes, parts, open_answers


def test_a_reader_following_a_real_kernel_gets_the_closed_file_and_changes_no_state(client, monkeypatch):
    ObservabilityConfig.set_override_mode(ObservabilityMode.OFF)
    monkeypatch.setenv("OBS_REVIEW_RECORD", "1")
    arms = {}
    for follow in (False, True):
        run_id = f"review_route_twin_{uuid.uuid4().hex[:8]}"
        folder = Path(RunArtifactRepository().base_dir) / run_id
        try:
            hashes, parts, open_answers = _run(run_id, client, follow)
            arms[follow] = (hashes, parts, open_answers, (folder / "review_record.jsonl").read_bytes())
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    hashes, parts, open_answers, on_disk = arms[True]
    assert b"".join(parts) == on_disk
    assert open_answers == TICKS
    assert hashes == arms[False][0]


def test_each_refusal_has_its_own_answer_and_names_no_path(client, run_folder):
    run_id, folder = run_folder
    unknown = _get(client, run_id)
    folder.mkdir(parents=True)
    bare = _get(client, run_id)
    record = folder / "review_record.jsonl"
    record.write_bytes(b"")
    empty = _get(client, run_id)
    record.write_bytes(b'{"type": "header"}\n')
    past = _get(client, run_id, offset=record.stat().st_size + 1)
    inside = _get(client, run_id, offset=2)
    at_end = _get(client, run_id, offset=record.stat().st_size)
    answers = [unknown, bare, past, inside, _get(client, "bad.id"), _get(client, "%2E%2E")]
    assert [r.status_code for r in answers] == [404, 404, 416, 400, 400, 400]
    assert "--review-record" in bare.json()["detail"] and "--review-record" not in unknown.json()["detail"]
    assert not any(str(folder.parent) in r.text for r in answers)
    assert (empty.status_code, empty.content, empty.headers["X-Record-State"]) == (200, b"", "open")
    assert (at_end.status_code, at_end.content, at_end.headers["X-Next-Offset"]) == (200, b"", str(record.stat().st_size))
    assert "X-Close-Reason" not in at_end.headers


def test_a_linked_record_is_refused(client, run_folder, tmp_path):
    run_id, folder = run_folder
    folder.mkdir(parents=True)
    (tmp_path / "secret").write_bytes(b"not for the reader\n")
    (folder / "review_record.jsonl").symlink_to(tmp_path / "secret")
    response = _get(client, run_id)
    assert response.status_code == 400 and b"not for the reader" not in response.content


@pytest.mark.parametrize("params", [{"offset": -1}, {"max_bytes": 0}, {"max_bytes": 1_048_577}, {"offset": "x"}])
def test_the_numbers_have_bounds(client, run_folder, params):
    assert _get(client, run_folder[0], **params).status_code == 422


def test_the_key_and_the_admission_limit_apply(client, run_folder):
    run_id = run_folder[0]
    path = f"/api/v1/observability/history/runs/{run_id}/review-record"
    assert client.get(path).status_code == 401
    codes = [client.get(path, headers=_AUTH).status_code for _ in range(60)]
    assert 429 in codes
