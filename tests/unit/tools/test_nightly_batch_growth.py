"""TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART: the pair and level counts of one run, from built rows."""
from __future__ import annotations

from dataclasses import replace

from tools.test_architecture import nightly_batch_activity as activity
from tools.test_architecture.nightly_batch_growth import growth_of

SETTINGS = activity.load_settings()


def _kinds(bodies):
    return growth_of(bodies, 2, 10, 3)["kinds"]


def test_three_of_a_kind_work_and_level_are_three_pairs_and_exactly_ten_percent_counts():
    # 100-110 is apart, 100-109 is not, 109-110 is not
    assert _kinds([("orc", "guard", 2, 100), ("orc", "guard", 2, 110), ("orc", "guard", 2, 109)]) == {"orc": [1, 3, 0, 3, 2]}


def test_another_kind_work_or_level_makes_no_pair_and_nor_does_level_one():
    bodies = [("orc", "guard", 2, 100), ("elf", "guard", 2, 200), ("orc", "smith", 2, 200), ("orc", "guard", 3, 200),
              ("orc", "guard", 1, 10), ("orc", "guard", 1, 200)]
    assert _kinds(bodies) == {"elf": [0, 0, 0, 1, 2], "orc": [0, 0, 1, 5, 3]}


def test_bodies_without_work_pair_with_each_other():
    assert _kinds([("wolf", None, 2, 50), ("wolf", None, 2, 70), ("wolf", "hunter", 2, 90)]) == {"wolf": [1, 1, 0, 3, 2]}


def test_grown_bodies_and_the_highest_level():
    assert _kinds([("wolf", None, 1, 5), ("wolf", None, 3, 5), ("wolf", None, 7, 5)]) == {"wolf": [0, 0, 2, 3, 7]}


def _row(tick, bodies, kind="tick"):
    return {"type": kind, "t": tick, "bodies": {str(eid): fields for eid, fields in bodies.items()}}


def _state(level=1, max_hp=100):
    return {"position": [0, 0], "goal": None, "alive": True, "level": level, "max_hp": max_hp}


def _record():
    """Three guards; body 2 reaches level 2 and then dies; body 3 has another work; body 4 never has a level."""
    bodies = [{"type": "body", "t": 0, "id": eid, "kind": "orc", "occupation": work}
              for eid, work in ((1, "guard"), (2, "guard"), (3, "smith"), (4, "guard"))]
    return [*bodies,
            _row(0, {1: _state(), 2: _state(), 3: _state(2, 300), 4: {"position": [0, 0], "goal": None, "alive": True}}, "key"),
            _row(1, {1: {"level": 2, "max_hp": 100}, 2: {"level": 2, "max_hp": 120}}),
            _row(2, {2: {"alive": False}})]


def test_the_last_level_and_full_health_count_also_of_a_body_that_died():
    assert activity.of_rows(_record(), SETTINGS)["growth"] == {
        "pair_level_from": 2, "apart_percent": 10, "grown_level": 3, "kinds": {"orc": [1, 1, 0, 3, 2]}}


def test_the_limits_come_from_the_settings_and_the_other_numbers_do_not_move():
    other = replace(SETTINGS, growth=activity.Growth(pair_level_from=3, apart_percent=50, grown_level=2, target_percent=10))
    plain, changed = activity.of_rows(_record(), SETTINGS), activity.of_rows(_record(), other)
    assert changed.pop("growth") == {"pair_level_from": 3, "apart_percent": 50, "grown_level": 2, "kinds": {"orc": [0, 0, 3, 3, 2]}}
    plain.pop("growth")
    assert changed == plain
