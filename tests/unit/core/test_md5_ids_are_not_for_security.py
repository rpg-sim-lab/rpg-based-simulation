"""The md5 calls in src/ derive ids and checksums, not secrets (TCK-20261019-SEMGREP-BASELINE-FINDINGS-IN-SRC-TRIAGE).

``usedforsecurity=False`` must not change a digest, so a replay fingerprint, a seeded id or a manifest checksum stays byte-identical.
"""
import hashlib
import json
import re
from pathlib import Path

import pytest

from src.observability.warehouse.clickhouse import calculate_checksum

ROOT = Path(__file__).resolve().parents[3]
MD5_FILES = [
    "src/domains/world_emergence/services.py",
    "src/lab/mutation.py",
    "src/observability/warehouse/clickhouse.py",
    "src/replay/fingerprint.py",
]


def test_manifest_checksum_is_unchanged():
    data = {"b": 2, "a": [1, 2]}
    assert calculate_checksum(data) == "a81c5444fbf095a1a5001299859fbe87"
    assert calculate_checksum(data) == hashlib.md5(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()


@pytest.mark.parametrize("path", MD5_FILES)
def test_every_md5_call_is_marked_not_for_security(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    calls = [line for line in text.splitlines() if "hashlib.md5(" in line]
    assert calls, path
    assert all(re.search(r"usedforsecurity\s*=\s*False", line) for line in calls), calls
