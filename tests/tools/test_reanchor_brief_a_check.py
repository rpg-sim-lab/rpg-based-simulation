"""Offline tests of the Brief A re-anchor kit's STOP gates (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT). No simulation runs."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"
sys.path.insert(0, str(KIT))
import reanchor_audit_rows_keep as keep  # noqa: E402
import reanchor_brief_a_check as check  # noqa: E402

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "simulation_quality" / "fixtures" / "grade_anchors.json"


def fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def rows(fx: dict) -> list[dict]:
    out = []
    for key in check.KEYS:
        pillars = {}
        for name, anchor in fx[key].items():
            if anchor.get("status") == "no-data":
                pillars[name] = {"grade": None, "norm": None, "raw": 0.0, "events": 0, "status": "no-data", "min_events": anchor["min_events"]}
            else:
                grade, score = check.APPROVED.get((key, name), (anchor["grade"], anchor["score"]))
                pillars[name] = {"grade": grade, "norm": score, "raw": score * 50, "events": 9}
        for rep in (1, 2):
            out.append({"key": key, "rep": rep, "exit": 0, "run_id": f"r{rep}", "audit_mode": True, "signals_zeroed": True, "pillars": copy.deepcopy(pillars), "overall": ["A", 1.0]})
    return out


def write_rows(tmp: Path, data: list[dict]) -> str:
    path = tmp / "rows.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    return str(path)


def pre(tmp: Path, data: list[dict], fx_path: str = str(FIXTURE)) -> list[str]:
    return check.pre(type("A", (), {"rows": write_rows(tmp, data), "fixture": fx_path, "r1": None})())


@pytest.mark.skipif(check.committed_problems(fixture()) != [], reason="the fixture no longer holds the committed values the ask was made against")
class TestBriefAReanchorCheck:
    def test_exclusion_list_is_every_other_pillar_of_the_two_keys(self):
        fx = fixture()
        excluded = check.exclusions(fx)
        assert len(excluded) == sum(len(fx[k]) for k in check.KEYS) - 3
        assert not set(excluded) & set(check.APPROVED)

    def test_pre_ok_on_an_identical_audit_pair_at_the_approved_values(self, tmp_path):
        assert pre(tmp_path, rows(fixture())) == []

    def test_pre_stops_on_a_pair_that_differs(self, tmp_path):
        data = rows(fixture())
        data[3]["pillars"]["COMBAT"]["norm"] = 0.25
        assert any("NOT identical" in p for p in pre(tmp_path, data))

    @pytest.mark.parametrize("field", ["audit_mode", "signals_zeroed"])
    def test_pre_stops_when_a_run_is_not_recorded_host_independent(self, tmp_path, field):
        data = rows(fixture())
        data[0][field] = None
        assert any("must be recorded True" in p for p in pre(tmp_path, data))

    def test_pre_stops_when_a_value_differs_from_the_approved_one(self, tmp_path):
        data = rows(fixture())
        for row in data[:2]:
            row["pillars"]["NARRATIVE"]["norm"] = 1.43147208
        assert any("a fresh owner ask" in p for p in pre(tmp_path, data))

    def test_pre_stops_when_a_run_is_missing(self, tmp_path):
        assert any("expected reps [1, 2]" in p for p in pre(tmp_path, rows(fixture())[:3]))

    def test_pre_stops_when_the_fixture_no_longer_holds_the_committed_value(self, tmp_path):
        fx = fixture()
        fx[check.FE42]["NARRATIVE"] = {"grade": "A", "score": 1.5}
        path = tmp_path / "fx.json"
        path.write_text(json.dumps(fx), encoding="utf-8")
        assert any("not the committed" in p for p in pre(tmp_path, rows(fixture()), str(path)))

    def _post(self, tmp_path: Path, new: dict, table_rows: list[tuple[str, str, str, str]]) -> list[str]:
        (tmp_path / "new.json").write_text(json.dumps(new), encoding="utf-8")
        (tmp_path / "ex.tsv").write_text("".join(f"{k}\t{p}\n" for k, p in check.exclusions(fixture())), encoding="utf-8")
        table = "run_key\tpillar\tmoved\texcluded\n" + "".join("\t".join(r) + "\n" for r in table_rows)
        (tmp_path / "t.tsv").write_text(table, encoding="utf-8")
        args = type("A", (), {"fixture": str(FIXTURE), "new": str(tmp_path / "new.json"), "table": str(tmp_path / "t.tsv"), "exclude": str(tmp_path / "ex.tsv")})()
        return check.post(args)

    def _good(self) -> tuple[dict, list[tuple[str, str, str, str]]]:
        fx, new = fixture(), fixture()
        for (key, pillar), (grade, score) in check.APPROVED.items():
            new[key][pillar] = {"grade": grade, "score": score}
        table = [(k, p, "True", "False") for k, p in check.APPROVED] + [(k, p, "False", "True") for k, p in check.exclusions(fx)]
        return new, table

    def test_post_ok_when_exactly_the_three_rows_are_written(self, tmp_path):
        new, table = self._good()
        assert self._post(tmp_path, new, table) == []

    def test_post_stops_when_a_fourth_row_is_written(self, tmp_path):
        new, table = self._good()
        new[check.GF123]["WORLD"] = {"grade": "D", "score": 0.05}
        assert any("not an approved row" in p for p in self._post(tmp_path, new, table))

    def test_post_stops_when_another_key_changes(self, tmp_path):
        new, table = self._good()
        other = next(k for k in new if not k.startswith("_") and k not in check.KEYS)
        new[other] = {}
        assert any("not one of the two named keys" in p for p in self._post(tmp_path, new, table))

    def test_post_stops_when_an_approved_row_is_written_at_another_value(self, tmp_path):
        new, table = self._good()
        new[check.GF123]["NARRATIVE"] = {"grade": "A", "score": 1.86}
        assert any("approved A 1.865" in p for p in self._post(tmp_path, new, table))

    def test_post_stops_when_the_table_keeps_a_fourth_row(self, tmp_path):
        new, table = self._good()
        table = [r if r[1] != "WORLD" or r[0] != check.GF123 else (r[0], r[1], "True", "False") for r in table]
        assert any("not the three approved rows" in p for p in self._post(tmp_path, new, table))


def test_move_runs_moves_the_named_run_dirs_and_deletes_nothing(tmp_path):
    runs = tmp_path / "data" / "runs"
    for name in ("a", "b", "other"):
        (runs / name).mkdir(parents=True)
        (runs / name / "simulation_events.jsonl").write_text("{}\n", encoding="utf-8")
    keep.move_runs(tmp_path / "keep", ["a", "b", "missing"], runs_dir=runs)
    assert sorted(p.name for p in (tmp_path / "keep").iterdir()) == ["a", "b"]
    assert (tmp_path / "keep" / "a" / "simulation_events.jsonl").exists()
    assert sorted(p.name for p in runs.iterdir()) == ["other"]
