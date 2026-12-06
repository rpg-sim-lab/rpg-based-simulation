"""Offline tests of the items 3+4 corpus pass kit (corpus_pass_summary, contract_volume_read, the spy's new entries). No simulation runs."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure"
sys.path.insert(0, str(KIT))
import contract_volume_read as cvr  # noqa: E402
import corpus_pass_summary as cps  # noqa: E402
import corpus_test_tally_spy as spy  # noqa: E402

CORPUS_TEST_FILE = Path(__file__).resolve().parents[2] / "tests" / "unit" / "worldassembly" / "test_corpus_diversity.py"
FIXTURE = json.loads((Path(__file__).resolve().parents[2] / "tests" / "simulation_quality" / "fixtures" / "grade_anchors.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("label", sorted(spy.TESTS))
def test_every_spy_test_exists_in_the_corpus_file_and_its_run_key_is_a_fixture_key(label):
    func, run_key = spy.TESTS[label]
    assert re.search(rf"^def {func}\(", CORPUS_TEST_FILE.read_text(encoding="utf-8"), re.M)
    assert run_key in FIXTURE


def test_checked_pillars_cover_every_new_spy_label():
    assert set(cps.CHECKED) == set(spy.TESTS) - {"FE123"}


def ev(tick, entity, etype, payload=None):
    return {"tick": tick, "entity_id": entity, "event_type": etype, "payload": payload or {}}


def contract_events(offers: dict[int, int]) -> list[dict]:
    return [ev(5, body, "contract_offer_created", {"contract_id": f"cnt_recruit_{body}_42_{n}"}) for body, count in offers.items() for n in range(count)]


def test_contract_read_lists_the_bodies_that_lose_or_lose_all_volume_and_their_kill_tick():
    pre = contract_events({1: 3, 2: 2, 3: 1}) + [ev(9, 3, "contract_offer_accepted", {"contract_id": "cnt_recruit_3_42_0"})]
    post = contract_events({1: 1, 2: 2}) + [ev(7, 1, "entity_killed", {"killer_id": 9})]
    bodies = {i: {"role": 4, "class": "NOVICE", "first": 1, "last": 100} for i in (1, 2, 3)}
    text = "\n".join(cvr.report(pre, post, bodies, bodies))
    assert "| contract_offer_created | 6 | 3 | -3 |" in text
    rows = cvr.body_rows(cvr.summarise(pre), cvr.summarise(post), bodies, bodies)
    assert [(r[1], r[0]) for r in rows] == [(3, -2), (1, -2), (2, 0)] or [(r[1], r[0]) for r in rows] == [(1, -2), (3, -2), (2, 0)]
    assert next(r for r in rows if r[1] == 1)[7] == 7  # kill tick on T
    assert "names no cause" in text


def test_contract_read_reports_when_matching_bodies_by_id_is_unsound():
    pre = {1: {"role": 4, "class": "NOVICE", "first": 1, "last": 9}, 2: {"role": 3, "class": "SMITH", "first": 1, "last": 9}}
    post = {1: {"role": 4, "class": "NOVICE", "first": 1, "last": 9}, 2: {"role": 4, "class": "NOVICE", "first": 1, "last": 9}, 5: {"role": 4, "class": "NOVICE", "first": 1, "last": 9}}
    line = cvr.identity_lines(pre, post)[0]
    assert "shared ids 2" in line and "only in T 1" in line and "role/class differ 1" in line


def write_arm(out: Path, arm: str, test: str, pillars: dict, verdict: str = "PASS", events: list[dict] | None = None) -> None:
    arm_dir = out / arm
    runs = arm_dir / "engine_data_runs" / "run"
    runs.mkdir(parents=True)
    (runs / "simulation_events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in (events or [])), encoding="utf-8")
    doc = {"test": test, "test_function": "f", "tree": "T", "verdict": verdict, "verdict_detail": "", "anchors": {}, "reports": [{"pillars": pillars}], "event_digest": "d",
           "engine_runs_moved_to": str(arm_dir / "engine_data_runs"), "positive_control": "PASS", "problems": [], "elapsed_s": 1}
    (arm_dir / "corpus_tally.json").write_text(json.dumps(doc), encoding="utf-8")


def pillar(score: float, grade: str) -> dict:
    return {"normalized_score": score, "grade": grade, "raw_score": score * 10, "event_count": 5, "status": "ok"}


def test_divergence_view_counts_events_ticks_and_bodies(tmp_path):
    events = [ev(10, 1, cps.DIVERGENCE), ev(10, 2, cps.DIVERGENCE), ev(30, 1, cps.DIVERGENCE), ev(31, 1, "other")]
    write_arm(tmp_path, "HERO_T", "HERO", {"COGNITION": pillar(2.0, "S")}, events=events)
    view = cps.divergence_view(cps.arm_doc(str(tmp_path), "HERO_T"))
    assert (view["count"], view["ticks"], view["bodies"], view["max_per_tick"], view["first"], view["last"]) == (3, 2, 2, 2, 10, 30)
    assert view["per_tick"] == {1: 1, 2: 1}


def test_hero_section_splits_the_move_at_pre_and_marks_a_missing_arm(tmp_path):
    write_arm(tmp_path, "HERO_PRE", "HERO", {"COGNITION": pillar(2.5, "S")}, events=[ev(1, 1, cps.DIVERGENCE)])
    text = "\n".join(cps.hero_section(str(tmp_path), FIXTURE))
    assert "| T (main: #1072 and #1068) | MISSING or VOID" in text and "SPLIT" not in text
    write_arm(tmp_path, "HERO_T", "HERO", {"COGNITION": pillar(2.0, "S")}, events=[ev(1, 1, cps.DIVERGENCE)])
    text = "\n".join(cps.hero_section(str(tmp_path), FIXTURE))
    assert "PRE -> T 2.000000 = #1068 (-0.500000)" in text and "#1072 plus anything else on main since 6331ff211" in text


def test_arm_section_prints_out_rows_as_numbers_and_names_a_void_arm(tmp_path):
    key = "urban_political_seed42_200t"
    committed = FIXTURE[key]["SOCIAL"]
    write_arm(tmp_path, "URB42_T1", "URB42", {"SOCIAL": pillar(committed["score"] * 0.5, committed["grade"])}, verdict="FAIL")
    text = "\n".join(cps.arm_section("URB42_T1", cps.arm_doc(str(tmp_path), "URB42_T1"), FIXTURE[key]))
    assert "OUT URB42_T1 SOCIAL" in text and "numbers only" in text and "**SOCIAL**" in text
    assert "MISSING or VOID" in "\n".join(cps.arm_section("URB42_PRE", None, FIXTURE[key]))


def test_brief_a_table_compares_the_tests_path_with_r4_audit_rows(tmp_path):
    key = "frontier_extended_seed42_200t"
    write_arm(tmp_path, "FE42_T", "FE42", {"NARRATIVE": pillar(1.5, "A")})
    r4 = {"NARRATIVE": {"norm": 1.5}, "COMBAT": {"norm": 0.3}}
    text = "\n".join(cps.arm_section("FE42_T", cps.arm_doc(str(tmp_path), "FE42_T"), FIXTURE[key], r4))
    assert re.search(r"\*\*NARRATIVE\*\* \| 1\.500000 \| A \|.*\| 1\.500000 \| yes \|", text)


def test_pair_section_reports_a_digest_only_difference(tmp_path):
    for arm, digest in (("URB42_T1", "a"), ("URB42_T2", "b")):
        write_arm(tmp_path, arm, "URB42", {"SOCIAL": pillar(1.0, "A")}, events=[ev(1, 1, "x")])
        doc_path = tmp_path / arm / "corpus_tally.json"
        doc = json.loads(doc_path.read_text(encoding="utf-8"))
        doc["event_digest"] = digest
        doc_path.write_text(json.dumps(doc), encoding="utf-8")
    assert "GATE0 URB42 DIGEST-ONLY" in "\n".join(cps.pair_section(str(tmp_path)))
