"""A ``class: report`` row (the gate's report-only event reads, TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS) is never judged and never enters a
baseline candidate, even when seeds carry different ones."""
from __future__ import annotations

from tests.unit.tools.test_rpg_gate_candidate import HASH, SEEDS, _build, _config, _pooled_doc, _seed_doc, _write
from tools.test_architecture import rpg_gate_report as rep


def _docs(with_report_rows: bool) -> dict:
    docs = {**{("w", s): _seed_doc(s) for s in SEEDS}, ("w", None): _pooled_doc()}
    if with_report_rows:
        for (_, seed), doc in docs.items():
            doc["metrics"].append({"id": "R1.adds", "class": "report", "scope": "run", "world": "w", "group": f"g{seed}", "key": "BIRTH", "value": float(seed or 0)})
    return docs


def test_report_rows_add_no_finding_and_no_candidate_row(tmp_path):
    plain, reported = _write(tmp_path / "plain", _docs(False)), _write(tmp_path / "reported", _docs(True))
    findings = [rep.evaluate(rep.load_documents(d, _config()), _config(), None, {}, HASH) for d in (plain, reported)]
    assert findings[0] == findings[1]
    candidates = [_build(d, milestone="M0") for d in (plain, reported)]
    assert candidates[0]["metrics"] == candidates[1]["metrics"]
