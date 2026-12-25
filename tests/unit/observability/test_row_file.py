"""The shared off-tick row writer (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE)."""
from __future__ import annotations

import json
import time
from typing import Any, Dict, List

from src.observability.row_file import RowFile, open_next_free


def _file(tmp_path, **kwargs: Any) -> RowFile:
    return RowFile(lambda: open_next_free(str(tmp_path), "rows"), kwargs.pop("queue_size", 100), "test rows", **kwargs)


def _lines(path: str) -> List[str]:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read().splitlines(keepends=True)


def _wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


def test_flush_each_drain_makes_whole_lines_visible_to_a_reader_before_close(tmp_path):
    rows = _file(tmp_path, flush_each_drain=True)
    for seq in range(3):
        assert rows.push({"seq": seq})
    assert _wait_for(lambda: len(_lines(rows.path)) == 3)
    lines = _lines(rows.path)
    assert all(line.endswith("\n") for line in lines)
    assert [json.loads(line)["seq"] for line in lines] == [0, 1, 2]
    rows.close({"type": "footer"})


def test_without_flush_a_short_file_is_written_only_at_close(tmp_path):
    rows = _file(tmp_path)
    rows.push({"seq": 0})
    assert _wait_for(lambda: rows.written == 1)
    assert _lines(rows.path) == []
    rows.close({"type": "footer"})
    assert len(_lines(rows.path)) == 2


def test_the_footer_is_the_last_whole_line_and_carries_the_writer_counts(tmp_path):
    rows = _file(tmp_path)
    for seq in range(5):
        rows.push({"seq": seq, "b": 1, "a": 2})
    rows.close({"type": "footer", "tick": 9})
    lines = _lines(rows.path)
    assert lines[-1].endswith("\n")
    footer: Dict[str, Any] = json.loads(lines[-1])
    assert footer == {"type": "footer", "tick": 9, "rows_enqueued": 5, "rows_written": 5, "write_failures": 0, "dropped": 0}
    assert lines[0] == '{"a": 2, "b": 1, "seq": 0}\n'  # keys sorted, one row per line
    assert len(lines) == 6


def test_the_byte_cap_sets_stopped_once_the_written_bytes_pass_it_and_counts_every_line(tmp_path):
    line = '{"seq": 0}\n'
    rows = _file(tmp_path, byte_cap=2 * len(line))
    rows.push({"seq": 0})
    rows.push({"seq": 1})
    assert _wait_for(lambda: rows.written == 2)
    assert not rows.stopped  # equal to the cap is not past it
    rows.push({"seq": 2})
    assert _wait_for(lambda: rows.stopped)
    rows.close({"type": "footer"})
    assert rows.bytes_written == 3 * len(line)
    assert sum(len(x) for x in _lines(rows.path)[:-1]) == rows.bytes_written


def test_no_cap_never_stops(tmp_path):
    rows = _file(tmp_path)
    for seq in range(50):
        rows.push({"seq": seq, "pad": "x" * 100})
    rows.close({"type": "footer"})
    assert rows.bytes_written > 5000
    assert not rows.stopped


def test_rows_pushed_while_the_queue_is_full_are_dropped_and_counted(tmp_path):
    rows = _file(tmp_path, queue_size=1)
    with rows._lock:  # the writer blocks on its first row, so the queue fills
        accepted = [rows.push({"seq": seq}) for seq in range(10)]
    rows.close({"type": "footer"})
    footer = json.loads(_lines(rows.path)[-1])
    assert accepted.count(False) == footer["dropped"] >= 8
    assert footer["rows_enqueued"] == footer["rows_written"] == accepted.count(True)
    assert footer["rows_enqueued"] + footer["dropped"] == 10


def test_close_leaves_no_writer_thread(tmp_path):
    rows = _file(tmp_path, flush_each_drain=True)
    thread = rows._worker._thread
    assert thread is not None and thread.is_alive()
    rows.push({"seq": 0})
    rows.close({"type": "footer"})
    assert not thread.is_alive()
    assert not rows._worker.is_alive()


def test_a_taken_name_gets_the_next_suffix(tmp_path):
    first, second = _file(tmp_path), _file(tmp_path)
    first.close({"type": "footer"})
    second.close({"type": "footer"})
    assert first.path.endswith("rows.jsonl") and second.path.endswith("rows_2.jsonl")


def test_a_close_that_discards_the_queued_rows_counts_them_as_dropped_and_the_footer_is_still_the_last_line(tmp_path):
    rows = _file(tmp_path)
    rows._worker.stop()  # nothing drains: every pushed row is still queued at close
    assert all(rows.push({"seq": seq}) for seq in range(3))
    rows.close({"type": "footer", "reason": "size_cap"}, discard_queued=True)
    lines = _lines(rows.path)
    assert len(lines) == 1 and lines[0].endswith("\n")
    footer = json.loads(lines[0])
    assert footer["dropped"] == 3 and footer["rows_enqueued"] == 3 and footer["rows_written"] == 0 and footer["reason"] == "size_cap"


class _FlakyFile:
    """A file whose flush fails while ``failing`` is set, as a full disk does: the write is taken, the flush raises."""

    def __init__(self, real) -> None:
        self.real = real
        self.failing = False

    def write(self, text: str) -> int:
        return self.real.write(text)

    def flush(self) -> None:
        if self.failing:
            raise OSError(28, "No space left on device")
        self.real.flush()

    def close(self) -> None:
        self.real.close()


def test_flushes_that_fail_for_a_while_are_counted_logged_once_and_in_the_footer(tmp_path, caplog):
    flaky: List[_FlakyFile] = []

    def factory():
        real, path = open_next_free(str(tmp_path), "rows")
        flaky.append(_FlakyFile(real))
        return flaky[0], path

    rows = RowFile(factory, 100, "test rows", flush_each_drain=True)
    flaky[0].failing = True
    for seq in range(3):
        rows.push({"seq": seq})
        assert _wait_for(lambda s=seq: rows.flush_failures == s + 1)
    assert rows.written == 3 and rows.lost_rows_possible() == 3  # handed to the file, but maybe not on disk
    flaky[0].failing = False
    rows.push({"seq": 3})
    assert _wait_for(lambda: rows.written == 4)
    rows.close({"type": "footer"})
    assert rows.flush_failures == 3
    assert sum("a flush failed" in r.getMessage() for r in caplog.records) == 1
    footer = json.loads(_lines(rows.path)[-1])
    assert footer["flush_failures"] == 3 and footer["rows_written"] == 4


def test_a_file_that_does_not_flush_each_drain_has_no_flush_count_in_its_footer(tmp_path):
    rows = _file(tmp_path)
    rows.close({"type": "footer"})
    assert "flush_failures" not in json.loads(_lines(rows.path)[-1])
