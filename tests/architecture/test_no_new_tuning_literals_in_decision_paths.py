"""No new tuning number lands in a decision package without a ruling (TCK-20261217-A-TUNING-LITERAL-PROBE-HOLDS-NEW-NUMBERS-IN-DECISION-CODE-TO-A-RULED-ALLOWLIST).

``tools/test_architecture/tuning_literal_scan.py`` finds numeric constants and compare literals in the gating packages of ``name_switch_scan.SCAN``. This test holds
them to ``tuning_literal_allowlist.yaml``: a new literal fails, a row whose literal is gone or counts fewer fails, and only a row in the frozen baseline may stay
``unruled``. Design principle P7 (``docs/world_rules/design_principles.md``): tuning lives in data. A probe never decides behaviour.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tools.test_architecture import tuning_literal_scan as scan

pytestmark = pytest.mark.architecture

REPO = Path(__file__).resolve().parents[2]
# The frozen baseline's sha256. Changing the baseline means changing this line too, so a reviewer sees it.
BASELINE_SHA256 = "81afd2a54e9f2b5719a75e91085f81b0d0ae26e055356a44caa0d9c357985857"


def test_every_tuning_literal_in_a_gating_package_has_an_allowlist_row():
    rows = scan.load_rows(REPO / scan.ALLOWLIST)
    _, baseline = scan.load_baseline(REPO / scan.BASELINE)
    print(scan.summary(rows))
    problems = scan.check(scan.scan_tree(REPO), rows, baseline, scan.ledger_ids(REPO))
    assert not problems, "\n".join(problems)


def test_the_baseline_is_the_frozen_one():
    assert scan.digest(REPO / scan.BASELINE) == BASELINE_SHA256, "the tuning-literal baseline changed: it is frozen (rows are added to the allowlist with a ruling)"


def test_the_allowlist_records_the_baseline_sha():
    sha, baseline = scan.load_baseline(REPO / scan.BASELINE)
    allowlist_sha, _ = scan.load_baseline(REPO / scan.ALLOWLIST)
    assert allowlist_sha == sha and len(sha) == 40
    assert baseline
