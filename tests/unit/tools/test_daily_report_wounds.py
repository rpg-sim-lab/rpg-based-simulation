"""The "Who is wounded?" table of the daily report: the sum over a made-up record, and the table over made-up runs."""
from tests.unit.tools.test_daily_report_score import page, worlds
from tools.test_architecture import daily_report_wounds as report
from tools.test_architecture import nightly_batch_activity as activity
from tools.test_architecture.nightly_batch_wounds import WoundSum


def _body(wounds, mode="HOLD"):
    return {"wounds": list(wounds), "movement_mode": mode}


def _summed():
    """Two bodies over two days of two ticks: body 1 is struck on day 1 only, body 2 never."""
    wounds = WoundSum(2)
    wounds.hit(1, 1)
    wounds.tick(1, [(1, _body(["cut", "cut"], "GUARD")), (2, _body([]))])
    wounds.tick(2, [(1, _body(["bruise", "cut"])), (2, _body([]))])
    wounds.tick(3, [(1, _body(["cut"])), (2, _body(["bruise"]))])
    return wounds.summary()


def test_the_sum_splits_by_day_and_by_who_fought_that_day():
    days = _summed()["days"]
    assert days["1"]["fighters"] == {"ticks": 2, "kinds": {"any": [1, 2, 4, 1], "cut": [1, 2, 3, 1], "bruise": [1, 1, 1, 0]}}
    assert days["1"]["others"] == {"ticks": 2, "kinds": {}}
    assert set(days["2"]) == {"others"}
    assert days["2"]["others"] == {"ticks": 2, "kinds": {"any": [2, 2, 2, 0], "cut": [1, 1, 1, 0], "bruise": [1, 1, 1, 0]}}


def test_a_record_without_the_field_gives_no_block():
    wounds = WoundSum(2)
    wounds.tick(1, [(1, {"movement_mode": "HOLD"})])
    assert wounds.summary() is None


def test_the_activity_sum_reads_the_record_rows_and_fight_marks():
    summed = activity.Activity(activity.load_settings(), ticks_per_day=2400)
    summed.feed({"type": "body", "id": 1, "kind": "human"})
    summed.feed({"type": "mark", "kind": "fight", "t": 1, "attacker": 9, "victim": 1})
    summed.feed({"type": "tick", "t": 1, "bodies": {"1": {"alive": True, "wounds": ["cut"], "movement_mode": "HOLD"}}})
    summed.feed({"type": "tick", "t": 2, "bodies": {}})
    assert summed.summary()["wounds"]["days"]["1"]["fighters"]["kinds"]["cut"] == [1, 2, 2, 0]


def test_the_table_adds_the_runs_and_shows_shares():
    cell = {"activity": {"wounds": _summed()}}
    said = report.lines({("a", 1): cell, ("b", 2): cell})
    assert said[:2] == ["### Who is wounded?", ""]
    assert "| 1 | fighters | any | 2 | 2.0 | 100% | 50% |" in said
    assert "| 1 | others | any | 0 | – | 0% | – |" in said
    assert "| 2 | others | cut | 2 | 1.0 | 50% | 0% |" in said


def test_an_older_batch_shows_a_dash_and_a_run_without_the_block_is_counted():
    older = report.lines({("a", 1): {"activity": {}}})
    assert older[-2] == "| – | – | – | – | – | – | – |"
    some = report.lines({("a", 1): {"activity": {}}, ("b", 1): {"activity": {"wounds": _summed()}}})
    assert some[2] == "Left out, because these numbers could not be read: 1 of 2 runs."


def test_the_page_shows_the_part_before_what_is_not_measured():
    said = page(worlds(1), worlds(1))
    assert said.index("### Is worn gear mended?") < said.index("### Who is wounded?") < said.index("### Not measured yet")
