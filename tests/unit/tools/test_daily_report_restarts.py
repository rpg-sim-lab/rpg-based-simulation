"""Acts begun again and again, and the long stands of creatures without needs: counted, with a control that is not, and a dash for a batch without the data."""
from __future__ import annotations

from tools.test_architecture import (
    daily_report_restarts,
    daily_report_stand,
    nightly_batch_restarts,
    nightly_batch_stand,
)
from tools.test_architecture.nightly_batch_record import needless_of


def _action(since: int, number: int = 7):
    return {"action": "eat", "since_tick": since, "until_tick": since + 19, "target": {"sort": "CORPSE", "number": number}}


def _tries(body: int, targets, stopped=(True, True, True)):
    """The rows and stop events of ``body`` trying one act after another, ten ticks each, on the corpses ``targets``."""
    rows, events = [], []
    for at, (number, stop) in enumerate(zip(targets, stopped)):
        begun = 1 + at * 10
        rows.append({"type": "tick", "t": begun, "bodies": {str(body): {"action": _action(begun, number)}}})
        rows.append({"type": "tick", "t": begun + 5, "bodies": {str(body): {"action": None}}})
        if stop:
            events.append({"event_type": "action_stopped", "tick": begun + 5, "entity_id": body, "payload": {"reason": "HIT"}})
    return rows, events


def _count(*tries):
    rows = sorted((row for found, _ in tries for row in found), key=lambda row: row["t"])
    return nightly_batch_restarts.count(rows, [event for _, found in tries for event in found])


def test_three_stops_in_a_row_on_one_target_count_the_body_once():
    assert _count(_tries(1, (7, 7, 7, 7), (True,) * 4), _tries(2, (7, 7, 7))) == {"groups": [["eat", "HIT", 2]]}


def test_another_target_or_a_try_that_ends_by_itself_ends_the_row():
    assert _count(_tries(1, (7, 7, 8)), _tries(2, (7, 7, 7, 7), (True, True, False, True))) == {"groups": []}


def test_a_record_without_actions_and_an_older_batch_show_a_dash():
    assert "not_read" in nightly_batch_restarts.count([{"type": "key", "t": 0, "bodies": {"1": {"hp": 5}}}], [])
    older = daily_report_restarts.lines({("w", 1): {}})
    assert older[-2] == "| – | – | – |"
    counted = daily_report_restarts.lines({("w", 1): {"restarts": {"groups": [["eat", "HIT", 2]]}}})
    assert "| eat | hit | 2 |" in counted


def _stands(needless):
    found = nightly_batch_stand.StandSum(2, (), lambda tick: False, needless)
    for tick in range(1, 6):
        found.tick(tick, [(1, "skeleton", "guard", {"position": [1, 1]}), (2, "human", "guard", {"position": [2, 2]})])
    return found.summary()


def test_the_stands_of_creatures_without_needs_have_a_number_of_their_own():
    assert _stands(["skeleton"])["without_needs"] == 1 and _stands([])["without_needs"] == 0
    assert "without_needs" not in _stands(None)
    for needless, shown in ((["skeleton"], "1"), (None, "–")):
        cells = {("w", 1): {"ticks_per_day": 2400, "activity": {"stands": _stands(needless)}}}
        assert f"by creatures without needs (the undead and their like): {shown}." in "\n".join(daily_report_stand.lines(cells, str, 5))


def test_the_undead_of_the_content_have_no_needs_and_people_do():
    needless = needless_of()
    assert "human" not in needless and needless
